import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.ingestion.filters import ensure_utc
from app.ingestion.multi_runner import SourceIngestionResult, run_sources
from app.ingestion.sources import NewsSource, get_sources_for_config, resolve_runtime_sources
from app.models.article import Article
from app.models.article_triage import ArticleTriage
from app.models.ingestion_checkpoint import IngestionCheckpoint
from app.services.client_configuration_service import get_client_config
from app.services.live_feed_service import publish_live_event

logger = logging.getLogger(__name__)


def plan_windows(
    gap_start: datetime,
    gap_end: datetime,
    *,
    window_hours: int = 24,
) -> list[tuple[datetime, datetime]]:
    """Slice [gap_start, gap_end] into newest-first windows of at most window_hours."""
    if window_hours <= 0:
        raise ValueError("window_hours must be greater than zero")

    start_utc = ensure_utc(gap_start)
    end_utc = ensure_utc(gap_end)
    if start_utc >= end_utc:
        return []

    step = timedelta(hours=window_hours)
    windows: list[tuple[datetime, datetime]] = []
    cursor = end_utc
    while cursor > start_utc:
        win_start = max(start_utc, cursor - step)
        windows.append((win_start, cursor))
        cursor = win_start
    return windows


def _serialize_windows(windows: list[tuple[datetime, datetime]]) -> list[list[str]]:
    return [[ensure_utc(s).isoformat(), ensure_utc(e).isoformat()] for s, e in windows]


def deserialize_windows(raw: list[list[str]] | None) -> list[tuple[datetime, datetime]]:
    if not raw:
        return []
    parsed: list[tuple[datetime, datetime]] = []
    for pair in raw:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            continue
        parsed.append(
            (
                ensure_utc(datetime.fromisoformat(pair[0])),
                ensure_utc(datetime.fromisoformat(pair[1])),
            )
        )
    return parsed


async def seed_gap_start(
    db: AsyncSession,
    company_id: int,
    source_names: list[str],
    *,
    backfill_max_days: int,
    window_hours: int = 24,
    now: datetime | None = None,
) -> datetime:
    """Seed gap start from company article history, detecting multi-day internal outages."""
    current = ensure_utc(now if now is not None else datetime.now(timezone.utc))
    floor_dt = current - timedelta(days=backfill_max_days)

    day_expr = func.date_trunc("day", Article.published_at)
    filters = [
        Article.published_at.is_not(None),
        Article.published_at >= floor_dt,
        Article.published_at <= current,
    ]
    if source_names:
        filters.append(
            or_(
                Article.company_id == company_id,
                Article.source_name.in_(source_names),
            )
        )
    else:
        filters.append(Article.company_id == company_id)

    stmt = (
        select(
            day_expr.label("day_bucket"),
            func.max(Article.published_at).label("max_pub"),
        )
        .where(*filters)
        .group_by(day_expr)
        .order_by(day_expr.desc())
    )
    rows = (await db.execute(stmt)).all()
    if not rows:
        return floor_dt

    gap_threshold_seconds = max(48 * 3600, 2 * window_hours * 3600)
    for idx in range(len(rows) - 1):
        newer_day = ensure_utc(rows[idx].day_bucket)
        older_day = ensure_utc(rows[idx + 1].day_bucket)
        if (newer_day - older_day).total_seconds() > gap_threshold_seconds:
            return max(floor_dt, ensure_utc(rows[idx + 1].max_pub))

    newest_pub = ensure_utc(rows[0].max_pub)
    return max(floor_dt, newest_pub)


async def get_or_create_checkpoint(
    db: AsyncSession,
    company_id: int,
    source_key: str,
) -> IngestionCheckpoint:
    cp = await db.scalar(
        select(IngestionCheckpoint).where(
            IngestionCheckpoint.company_id == company_id,
            IngestionCheckpoint.source_key == source_key,
        )
    )
    if cp is not None:
        return cp
    cp = IngestionCheckpoint(
        company_id=company_id,
        source_key=source_key,
        status="pending",
        windows_total=0,
        windows_done=0,
    )
    db.add(cp)
    await db.commit()
    await db.refresh(cp)
    return cp


async def _company_source_names(db: AsyncSession, company_id: int) -> list[str]:
    try:
        config = await get_client_config(db, company_id)
        return [s.name for s in get_sources_for_config(config)]
    except Exception:
        return []


async def plan_source_catchup(
    db: AsyncSession,
    company_id: int,
    source: NewsSource,
    *,
    now: datetime | None = None,
    backfill_max_days: int | None = None,
    poll_interval_seconds: int | None = None,
    window_hours: int | None = None,
    force_days: int | None = None,
) -> IngestionCheckpoint:
    current = ensure_utc(now if now is not None else datetime.now(timezone.utc))
    max_days = backfill_max_days or settings.backfill_max_days
    interval_sec = (
        poll_interval_seconds
        if poll_interval_seconds is not None
        else settings.live_ingestion_interval_seconds
    )
    win_hours = window_hours or settings.backfill_window_hours

    cp = await get_or_create_checkpoint(db, company_id, source.key)
    floor_dt = current - timedelta(days=force_days or max_days)

    existing_pending = deserialize_windows(cp.pending_windows)
    if existing_pending and force_days is None:
        top_edge = ensure_utc(cp.target_through) if cp.target_through else existing_pending[0][1]
        if (current - top_edge).total_seconds() > max(2 * interval_sec, 60):
            if getattr(source, "supports_date_windows", True):
                extra = plan_windows(top_edge, current, window_hours=win_hours)
            else:
                extra = [(top_edge, current)]
            combined = extra + existing_pending
            cp.pending_windows = _serialize_windows(combined)
            cp.windows_total = (cp.windows_done or 0) + len(combined)
            cp.target_through = current
        cp.status = "catching_up"
        await db.commit()
        await db.refresh(cp)
        return cp

    if force_days is not None:
        gap_start = floor_dt
    elif cp.covered_through is None:
        source_names = await _company_source_names(db, company_id)
        gap_start = await seed_gap_start(
            db,
            company_id,
            source_names,
            backfill_max_days=max_days,
            window_hours=win_hours,
            now=current,
        )
    else:
        gap_start = max(floor_dt, ensure_utc(cp.covered_through))

    gap_seconds = max(0.0, (current - gap_start).total_seconds())
    if gap_seconds <= 2 * interval_sec and force_days is None:
        if cp.covered_through is None:
            cp.covered_through = gap_start
        if cp.backfill_floor is None:
            cp.backfill_floor = gap_start
        cp.status = "idle"
        cp.pending_windows = []
        await db.commit()
        await db.refresh(cp)
        return cp

    if getattr(source, "supports_date_windows", True):
        windows = plan_windows(gap_start, current, window_hours=win_hours)
    else:
        windows = [(gap_start, current)]

    if cp.backfill_floor is None:
        cp.backfill_floor = gap_start
    else:
        cp.backfill_floor = min(ensure_utc(cp.backfill_floor), gap_start)
    if cp.covered_through is None:
        cp.covered_through = gap_start
    cp.target_through = current
    cp.pending_windows = _serialize_windows(windows)
    cp.windows_done = 0
    cp.windows_total = len(windows)
    cp.status = "catching_up" if windows else "idle"
    await db.commit()
    await db.refresh(cp)
    return cp


async def execute_catchup_window(
    db: AsyncSession,
    *,
    company_id: int,
    source: NewsSource,
    since: datetime,
    until: datetime,
    queue_task_fn=None,
    newsapi_api_key: str | None = None,
    newsapi_base_url: str | None = None,
    backfill_max_days: int | None = None,
    gdelt_min_interval_seconds: float | None = None,
    now: datetime | None = None,
) -> SourceIngestionResult:
    since_utc = ensure_utc(since)
    until_utc = ensure_utc(until)
    current = ensure_utc(now if now is not None else datetime.now(timezone.utc))
    max_days = backfill_max_days or settings.backfill_max_days

    cp = await get_or_create_checkpoint(db, company_id, source.key)

    results = await run_sources(
        db=db,
        sources=[source],
        newsapi_api_key=newsapi_api_key if newsapi_api_key is not None else settings.newsapi_api_key,
        newsapi_base_url=newsapi_base_url or settings.newsapi_base_url,
        per_source_limit=None,
        max_age_days=max(max_days, int((current - since_utc).days) + 2),
        since=since_utc,
        until=until_utc,
        require_published_at=True,
        gdelt_min_interval_seconds=(
            gdelt_min_interval_seconds
            if gdelt_min_interval_seconds is not None
            else settings.gdelt_min_request_interval_seconds
        ),
    )
    result = results[0]

    if result.error:
        cp.last_error = result.error
        await db.commit()
        raise RuntimeError(result.error)

    if result.warning:
        cp.last_error = result.warning
        if "gdelt" in source.source_type.lower():
            # Let Celery retry GDELT rate limits via exception, keeping window pending.
            await db.commit()
            raise RuntimeError(result.warning)
        # Non-retriable plan limits (e.g. NewsAPI Developer 426/maximumResultsReached)
        # pop the window cleanly as a warning without blocking remaining catch-up.

    pending = deserialize_windows(cp.pending_windows)
    remaining = [
        pair
        for pair in pending
        if not (
            abs((pair[0] - since_utc).total_seconds()) < 1
            and abs((pair[1] - until_utc).total_seconds()) < 1
        )
    ]

    cp.pending_windows = _serialize_windows(remaining)
    cp.windows_done = (cp.windows_done or 0) + 1
    if not result.warning:
        cp.last_success_at = current
        cp.last_error = None

    if not remaining:
        target = ensure_utc(cp.target_through) if cp.target_through else until_utc
        if cp.covered_through is None:
            cp.covered_through = max(target, until_utc)
        else:
            cp.covered_through = max(ensure_utc(cp.covered_through), target, until_utc)
        cp.status = "idle"
    else:
        cp.status = "catching_up"

    await db.commit()
    await db.refresh(cp)

    if queue_task_fn is not None:
        for article_id in result.inserted_article_ids:
            queue_task_fn(
                "processing.process_backfill_article",
                args=[article_id, company_id],
                queue=settings.backfill_queue_name,
            )

    logger.info(
        "Catch-up window source=%s range=%s..%s collected=%d inserted=%d skipped=%d undated=%d rejected=%d remaining=%d",
        source.key,
        since_utc.isoformat(),
        until_utc.isoformat(),
        result.collected,
        result.inserted,
        result.skipped,
        result.undated,
        result.rejected,
        len(remaining),
    )

    if result.inserted_article_ids:
        await publish_live_event(
            "article_inserted",
            company_id,
            {"count": len(result.inserted_article_ids), "source_key": source.key},
        )

    percent = (
        round((cp.windows_done / cp.windows_total) * 100, 1)
        if cp.windows_total
        else 100.0
    )
    await publish_live_event(
        "backfill_progress",
        company_id,
        {
            "source_key": source.key,
            "windows_done": cp.windows_done,
            "windows_total": cp.windows_total,
            "percent": min(100.0, percent),
            "covered_through": cp.covered_through.isoformat() if cp.covered_through else None,
            "inserted": result.inserted,
        },
    )

    if not remaining:
        await publish_live_event(
            "backfill_completed",
            company_id,
            {
                "source_key": source.key,
                "covered_through": cp.covered_through.isoformat() if cp.covered_through else None,
            },
        )

    return result


async def mark_window_exhausted_warning(
    db: AsyncSession,
    *,
    company_id: int,
    source_key: str,
    since: datetime,
    until: datetime,
    error_message: str,
) -> None:
    """When retries exhaust (e.g. persistent upstream 429), record error without looping infinitely."""
    cp = await get_or_create_checkpoint(db, company_id, source_key)
    since_utc = ensure_utc(since)
    until_utc = ensure_utc(until)
    pending = deserialize_windows(cp.pending_windows)
    remaining = [
        pair
        for pair in pending
        if not (
            abs((pair[0] - since_utc).total_seconds()) < 1
            and abs((pair[1] - until_utc).total_seconds()) < 1
        )
    ]
    cp.pending_windows = _serialize_windows(remaining)
    cp.last_error = error_message[:1000]
    if not remaining:
        cp.status = "degraded"
    await db.commit()


async def get_coverage_summary(
    db: AsyncSession,
    *,
    company_id: int,
    now: datetime | None = None,
) -> dict[str, Any]:
    current = ensure_utc(now if now is not None else datetime.now(timezone.utc))
    checkpoints = list(
        (
            await db.execute(
                select(IngestionCheckpoint).where(
                    IngestionCheckpoint.company_id == company_id
                )
            )
        )
        .scalars()
        .all()
    )
    if not checkpoints:
        return {
            "is_catching_up": False,
            "covered_through": None,
            "gap_seconds": None,
            "oldest_covered": None,
            "windows_total": 0,
            "windows_done": 0,
        }

    is_catching_up = any(
        cp.status == "catching_up" and bool(cp.pending_windows)
        for cp in checkpoints
    )
    covered_dates = [
        ensure_utc(cp.covered_through)
        for cp in checkpoints
        if cp.covered_through is not None
    ]
    floor_dates = [
        ensure_utc(cp.backfill_floor)
        for cp in checkpoints
        if cp.backfill_floor is not None
    ]
    windows_total = sum(cp.windows_total or 0 for cp in checkpoints)
    windows_done = sum(cp.windows_done or 0 for cp in checkpoints)

    # Report the latest completed edge during catch-up or min/max covered_through
    effective_covered = max(covered_dates) if covered_dates else None
    gap_seconds = (
        max(0, int((current - effective_covered).total_seconds()))
        if effective_covered is not None
        else None
    )

    return {
        "is_catching_up": is_catching_up,
        "covered_through": effective_covered.isoformat() if effective_covered else None,
        "gap_seconds": gap_seconds,
        "oldest_covered": min(floor_dates).isoformat() if floor_dates else None,
        "windows_total": windows_total,
        "windows_done": min(windows_done, windows_total) if windows_total else windows_done,
    }


async def get_coverage_report(
    db: AsyncSession,
    *,
    company_id: int,
    days: int | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    current = ensure_utc(now if now is not None else datetime.now(timezone.utc))
    lookback_days = days or settings.backfill_max_days
    end_date = current.date()
    start_date = end_date - timedelta(days=lookback_days - 1)
    start_dt = datetime(start_date.year, start_date.month, start_date.day, tzinfo=timezone.utc)

    source_names = await _company_source_names(db, company_id)
    day_expr = func.date_trunc("day", Article.published_at)

    article_filters = [
        Article.published_at.is_not(None),
        Article.published_at >= start_dt,
        Article.published_at <= current,
    ]
    if source_names:
        article_filters.append(
            or_(
                Article.company_id == company_id,
                ArticleTriage.id.is_not(None),
                Article.source_name.in_(source_names),
            )
        )
    else:
        article_filters.append(
            or_(
                Article.company_id == company_id,
                ArticleTriage.id.is_not(None),
            )
        )

    rows = (
        await db.execute(
            select(
                day_expr.label("day_bucket"),
                func.count(func.distinct(Article.id)).label("article_count"),
                func.count(func.distinct(ArticleTriage.article_id)).label("processed_count"),
            )
            .outerjoin(
                ArticleTriage,
                and_(
                    ArticleTriage.article_id == Article.id,
                    ArticleTriage.company_id == company_id,
                ),
            )
            .where(*article_filters)
            .group_by(day_expr)
            .order_by(day_expr.asc())
        )
    ).all()

    counts_by_day: dict[date, tuple[int, int]] = {}
    for row in rows:
        day_dt = ensure_utc(row.day_bucket).date()
        counts_by_day[day_dt] = (int(row.article_count), int(row.processed_count))

    checkpoints = list(
        (
            await db.execute(
                select(IngestionCheckpoint)
                .where(IngestionCheckpoint.company_id == company_id)
                .order_by(IngestionCheckpoint.source_key.asc())
            )
        )
        .scalars()
        .all()
    )

    def _day_attempted(day_value: date) -> bool:
        d_start = datetime(day_value.year, day_value.month, day_value.day, tzinfo=timezone.utc)
        d_end = d_start + timedelta(days=1)
        for cp in checkpoints:
            if cp.last_success_at is None:
                continue
            floor_v = ensure_utc(cp.backfill_floor or cp.covered_through or cp.last_success_at)
            top_v = ensure_utc(cp.target_through or cp.covered_through or cp.last_success_at)
            if d_end <= floor_v or d_start >= top_v:
                continue
            pending = deserialize_windows(cp.pending_windows)
            is_still_pending = any(p_s < d_end and p_e > d_start for p_s, p_e in pending)
            if not is_still_pending:
                return True
        return False

    coverage_days: list[dict[str, Any]] = []
    for offset in range(lookback_days):
        day_val = start_date + timedelta(days=offset)
        art_count, proc_count = counts_by_day.get(day_val, (0, 0))
        if art_count > 0:
            day_status = "covered"
        elif _day_attempted(day_val):
            day_status = "source returned none"
        else:
            day_status = "not attempted"
        coverage_days.append(
            {
                "date": day_val.isoformat(),
                "article_count": art_count,
                "processed_count": proc_count,
                "status": day_status,
            }
        )

    return {
        "company_id": company_id,
        "days": lookback_days,
        "sources": [
            {
                "source_key": cp.source_key,
                "status": cp.status,
                "covered_through": cp.covered_through.isoformat() if cp.covered_through else None,
                "backfill_floor": cp.backfill_floor.isoformat() if cp.backfill_floor else None,
                "last_success_at": cp.last_success_at.isoformat() if cp.last_success_at else None,
                "last_error": cp.last_error,
                "windows_total": cp.windows_total,
                "windows_done": cp.windows_done,
            }
            for cp in checkpoints
        ],
        "coverage": coverage_days,
    }
