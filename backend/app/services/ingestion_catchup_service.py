"""Daily coverage belongs to the company. Legacy range hints never establish completeness."""

from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from hashlib import sha256
import json
import random
from uuid import uuid4
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select, text
from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings
from app.ingestion.archive import ProviderFailure, archive_page
from app.ingestion.runner import run_collector
from app.ingestion.sources import resolve_runtime_sources
from app.models.company import Company
from app.models.ingestion_checkpoint import IngestionCheckpoint
from app.services.client_configuration_service import get_client_config

UTC = timezone.utc
DONE = {"complete", "complete_no_results"}
UNAVAILABLE = {"source_unavailable", "outside_provider_retention"}


def bounds(day, zone):
    return tuple(
        datetime.combine(day + timedelta(days=i), time.min, zone).astimezone(UTC) for i in (0, 1)
    )


def day_status(states):
    if not states:
        return "pending"
    if all(state in DONE for state in states):
        return "complete_no_results" if set(states) == {"complete_no_results"} else "complete"
    for state in (
        "in_progress",
        "retry_pending",
        "failed",
        "pending",
        "partial",
        "source_unavailable",
        "outside_provider_retention",
    ):
        if state in states:
            return state
    return "pending"


def progress(first, today, states):
    edge = first
    counts = Counter()
    for i in range((today - first).days):
        day = first + timedelta(days=i)
        status = day_status(states.get(day, []))
        counts[status] += 1
        if day == edge and status in DONE:
            edge += timedelta(days=1)
    total = sum(counts.values())
    done = sum(counts[s] for s in DONE)
    return dict(
        windows_total=total,
        windows_done=done,
        percent=done * 100 // total if total else 0,
        pending=counts["pending"] + counts["in_progress"],
        failed=counts["failed"],
        retrying=counts["retry_pending"],
        partial=counts["partial"],
        unavailable=sum(counts[s] for s in UNAVAILABLE),
        contiguous_date=(edge - timedelta(days=1)).isoformat() if edge > first else None,
    )


async def get_or_create_checkpoint(db, company_id, source_key):
    await db.execute(
        insert(IngestionCheckpoint)
        .values(company_id=company_id, source_key=source_key)
        .on_conflict_do_nothing()
    )
    return await db.scalar(
        select(IngestionCheckpoint).filter_by(company_id=company_id, source_key=source_key)
    )


async def configured(db, company_id):
    company = await db.scalar(select(Company).filter_by(id=company_id, is_active=True))
    if company is None:
        return []
    config = await get_client_config(db, company_id)
    return resolve_runtime_sources(
        config,
        include_gdelt=settings.gdelt_enabled,
        include_newsapi=settings.newsapi_enabled,
        newsapi_api_key=settings.newsapi_api_key,
    )


def fingerprint(source, zone):
    return sha256((repr(source) + str(zone)).encode()).hexdigest()


async def reconcile(db, company_id, sources, now):
    if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(88712,:id)"), {"id": company_id}):
        await db.rollback()
        return False
    company = await db.scalar(select(Company).filter_by(id=company_id, is_active=True))
    if not company:
        await db.rollback()
        return False
    zone = ZoneInfo(settings.monitoring_zones.get(company_id, settings.monitoring_timezone))
    today = now.astimezone(zone).date()
    start = settings.monitoring_starts.get(company_id)
    existing = await db.scalar(
        text("SELECT min(calendar_start) FROM ingestion_checkpoints WHERE company_id=:id"),
        {"id": company_id},
    )
    first = (
        date.fromisoformat(start)
        if start
        else existing
        or max(
            company.created_at.astimezone(zone).date(),
            today - timedelta(days=settings.backfill_max_days),
        )
    )
    for source in sources:
        cp = await get_or_create_checkpoint(db, company_id, source.key)
        signature = fingerprint(source, zone)
        params = dict(cid=company_id, key=source.key, first=first, today=today, zone=str(zone), now=now)
        if cp.query_hash != signature or cp.calendar_start != first:
            await db.execute(
                text("""UPDATE ingestion_days SET status='pending',cursor=NULL,token=NULL,
                completed=NULL,retry_at=NULL,attempts=0,reason=NULL,tried=NULL,
                started_at=NULL,requested_at=NULL,requested_count=0,fetched=NULL,pages=0,
                start_at=day::timestamp AT TIME ZONE :zone,
                end_at=(day+1)::timestamp AT TIME ZONE :zone,
                target=least((day+1)::timestamp AT TIME ZONE :zone,:now)
                WHERE company_id=:cid AND source_key=:key AND day BETWEEN :first AND :today"""),
                params,
            )
            cp.query_hash = signature
            cp.calendar_start = first
            cp.calendar_zone = str(zone)
            cp.covered_through = None
        cp.target_through = now
        cp.backfill_floor = bounds(first, zone)[0]
        # Generate at most 366 missing rows per tick plus the current day.
        await db.execute(
            text("""INSERT INTO ingestion_days(company_id,source_key,day,start_at,end_at,target)
            SELECT :cid,:key,d,d::timestamp AT TIME ZONE :zone,(d+1)::timestamp AT TIME ZONE :zone,
                   least((d+1)::timestamp AT TIME ZONE :zone,:now)
            FROM (SELECT CAST(:first AS date)+i AS d FROM generate_series(0,CAST(:today AS date)-CAST(:first AS date)) i
                  WHERE NOT EXISTS (SELECT 1 FROM ingestion_days WHERE company_id=:cid AND source_key=:key
                                    AND day=CAST(:first AS date)+i)
                  ORDER BY (i=CAST(:today AS date)-CAST(:first AS date)) DESC,i LIMIT 367) missing
            ON CONFLICT DO NOTHING"""),
            params,
        )
        await db.execute(
            text("""UPDATE ingestion_days SET target=least(end_at,:now),status='pending',retry_at=NULL,
                completed=NULL,attempts=0,cursor=NULL,reason=NULL
            WHERE company_id=:cid AND source_key=:key AND status NOT IN ('in_progress','retry_pending','source_unavailable','failed')
            AND day BETWEEN :first AND :today AND (
                (target<end_at AND day<:today) OR
                (day=:today AND cursor IS NULL AND target<CAST(:now AS timestamptz) - interval '30 minutes' AND status='partial') OR
                (day>=CAST(:today AS date)-CAST(:overlap AS integer) AND day<:today AND fetched<CAST(:now AS timestamptz) - interval '12 hours'
                 AND status IN ('complete','complete_no_results','partial') AND cursor IS NULL))"""),
            {**params, "overlap": settings.recovery_overlap_days},
        )
        if (
            source.source_type == "gdelt"
            or not source.supports_date_windows
            or (source.source_type == "newsapi" and settings.recovery_newsapi_budget <= 0)
        ):
            reason = {"gdelt": "index_time_only", "newsapi": "archive_budget_disabled"}.get(
                source.source_type, "live_feed_only"
            )
            await db.execute(
                text("""UPDATE ingestion_days SET status='source_unavailable',reason=:reason,
                tried=:now,attempts=attempts+1,updated_at=:now WHERE company_id=:cid AND source_key=:key
                AND status='pending' AND day BETWEEN :first AND :today"""),
                {**params, "reason": reason},
            )
        elif source.source_type == "newsapi":
            await db.execute(
                text("""UPDATE ingestion_days SET status='pending',reason=NULL WHERE
                company_id=:cid AND source_key=:key AND reason='archive_budget_disabled'"""),
                params,
            )
        stats = (
            await db.execute(
                text(
                    """SELECT count(*) FILTER (WHERE status IN ('complete','complete_no_results'))
            FROM ingestion_days WHERE company_id=:cid AND source_key=:key AND day>=:first AND day<:today"""
                ),
                params,
            )
        ).one()
        cp.windows_total = max(0, (today - first).days)
        cp.windows_done = stats[0]
        # A partially materialized calendar must stop at its first absent date.
        edge = (
            await db.scalar(
                text("""SELECT min(d) FROM (
            SELECT CAST(:first AS date)+i d FROM generate_series(0,CAST(:today AS date)-CAST(:first AS date)-1) i
            ) dates WHERE NOT EXISTS (SELECT 1 FROM ingestion_days WHERE company_id=:cid AND source_key=:key
              AND day=d AND status IN ('complete','complete_no_results'))"""),
                params,
            )
            if stats[0]
            else first
        )
        cp.covered_through = bounds(edge or today, zone)[0] if (edge or today) > first else None
        cp.status = "catching_up" if cp.windows_done < cp.windows_total else "idle"
    await db.commit()
    return True


async def claim(db, cid, source, now, *, requested_day=None, days=None):
    # Fence all writers for this company/source, including concurrent startups.
    params = dict(cid=cid, key=source.key, now=now, token=uuid4().hex, requested=requested_day)
    cp = (
        await db.execute(
            text("""SELECT calendar_start,calendar_zone,query_hash FROM ingestion_checkpoints
        WHERE company_id=:cid AND source_key=:key FOR UPDATE SKIP LOCKED"""),
            params,
        )
    ).first()
    if not cp or not cp.calendar_start or cp.query_hash != fingerprint(source, cp.calendar_zone):
        await db.rollback()
        return None
    params.update(first=cp.calendar_start, today=now.astimezone(ZoneInfo(cp.calendar_zone)).date())
    if days:
        params["first"] = max(cp.calendar_start, params["today"] - timedelta(days=days))
    row = (
        (
            await db.execute(
                text("""WITH next_day AS (
        SELECT day FROM ingestion_days WHERE company_id=:cid AND source_key=:key
          AND day BETWEEN :first AND :today
          AND (CAST(:requested AS date) IS NULL OR day=:requested)
          AND status IN ('pending','retry_pending','in_progress','partial','failed')
          AND (retry_at<=:now OR (retry_at IS NULL AND status='pending'))
          AND NOT EXISTS (SELECT 1 FROM ingestion_days WHERE company_id=:cid AND source_key=:key
                          AND day BETWEEN :first AND :today
                          AND (status='in_progress' OR reason IN ('rate_limited','daily_budget')) AND retry_at>:now)
        ORDER BY (day=:today AND attempts=0) DESC, (status='in_progress') DESC,
                 (day=CAST(:today AS date)-1 AND attempts=0) DESC,
                 tried NULLS FIRST,
                 CASE WHEN (SELECT count(*) FROM ingestion_days WHERE company_id=:cid
                      AND source_key=:key AND day BETWEEN :first AND :today AND requested_at IS NOT NULL)
                      % 2=1 THEN day END DESC, day
        LIMIT 1 FOR UPDATE SKIP LOCKED)
        UPDATE ingestion_days SET status='in_progress',started_at=NULL,attempts=attempts+1,tried=:now,updated_at=:now,
        token=:token,retry_at=CAST(:now AS timestamptz)+interval '15 minutes'
        WHERE company_id=:cid AND source_key=:key AND day=(SELECT day FROM next_day) RETURNING *"""),
                params,
            )
        )
        .mappings()
        .first()
    )
    await db.commit()
    return row


async def finish(db, row, now, *, page=None, result=None, failure=None):
    cursor = row["cursor"] or {}
    delay = None
    reason = None
    status = "partial"
    if failure:
        reason = failure.reason
        status = failure.status
        if reason in ("live_poll_active", "provider_busy"):
            delay = max(15, failure.retry_after)
        elif status == "retry_pending":
            failures = cursor.get("failures", 0) + 1
            cursor = {**cursor, "failures": failures}
            if failures >= settings.recovery_retry_limit:
                status = "failed"
                cursor["failures"] = 0
                delay = 86400
            else:
                delay = 60 * 2 ** min(failures, 8) + random.randint(1, 30)
            delay = max(delay, failure.retry_after)
    else:
        cursor = page.cursor
        if cursor:
            delay = 1
            reason = "more_pages"
        elif page.partial:
            reason = "unverified_archive_or_cap"
        elif row["target"] < row["end_at"]:
            reason = "open_day"
        else:
            status = "complete" if row["discovered"] or result.collected else "complete_no_results"
    params = dict(
        cid=row["company_id"],
        key=row["source_key"],
        day=row["day"],
        token=row["token"],
        now=now,
        status=status,
        reason=reason,
        cursor=json.dumps(cursor) if cursor else None,
        retry=now + timedelta(seconds=delay) if delay else None,
        success=not failure,
        complete=status in DONE,
        found=result.collected if result else 0,
        rejected=result.rejected if result else 0,
        duplicates=result.skipped - result.rejected - result.undated if result else 0,
    )
    changed = await db.execute(
        text("""UPDATE ingestion_days SET status=:status,reason=:reason,
        cursor=CAST(:cursor AS jsonb),retry_at=:retry,updated_at=:now,token=NULL,
        pages=pages+CAST(:success AS boolean)::int, fetched=CASE WHEN :success THEN :now ELSE fetched END,
        completed=CASE WHEN :complete THEN :now ELSE NULL END,
        discovered=discovered+:found,rejected=rejected+:rejected,duplicates=duplicates+:duplicates
        WHERE company_id=:cid AND source_key=:key AND day=:day AND token=:token"""),
        params,
    )
    await db.commit()
    return status if changed.rowcount else "stale"


async def recover(db, company_id, source, row, fetch_page=archive_page):
    # Claiming a job is not evidence that a provider was contacted.
    started = datetime.now(UTC)
    changed = await db.execute(
        text("""UPDATE ingestion_days SET started_at=:now,requested_at=:now,
        requested_count=requested_count+1 WHERE company_id=:cid AND source_key=:key
        AND day=:day AND token=:token AND started_at IS NULL"""),
        dict(now=started, cid=company_id, key=source.key, day=row["day"], token=row["token"]),
    )
    await db.commit()
    if not changed.rowcount:
        return "stale"
    try:
        page = await fetch_page(source, row["start_at"], row["target"], row["cursor"] or {})
        result = await run_collector(
            db,
            page,
            company_id=company_id,
            recovery_day=row["day"],
            recovery_lease=(source.key, row["token"]),
            since=row["start_at"],
            until=row["target"],
            require_published_at=True,
            max_age_days=max(2, (datetime.now(UTC) - row["start_at"]).days + 2),
        )
    except Exception as error:
        await db.rollback()
        failure = (
            error
            if isinstance(error, ProviderFailure)
            else ProviderFailure(
                "network_error"
                if isinstance(error, (httpx.HTTPError, TimeoutError))
                else "collection_error"
            )
        )
        return await finish(db, row, datetime.now(UTC), failure=failure)
    return await finish(db, row, datetime.now(UTC), page=page, result=result)


async def get_coverage_summary(db, *, company_id, now=None, details=False):
    now = now or datetime.now(UTC)
    sources = await configured(db, company_id)
    keys = [s.key for s in sources]
    zone = ZoneInfo(settings.monitoring_zones.get(company_id, settings.monitoring_timezone))
    today = now.astimezone(zone).date()
    params = dict(cid=company_id, keys=keys, today=today)
    first = await db.scalar(
        text("""SELECT min(calendar_start) FROM ingestion_checkpoints
        WHERE company_id=:cid AND source_key=ANY(:keys)"""),
        params,
    )
    if not first:
        return dict(
            is_catching_up=True,
            activity="checking",
            windows_done=0,
            windows_total=0,
            covered_through=None,
            oldest_covered=None,
            gap_seconds=None,
            percent=0,
        )
    rows = (
        (
            await db.execute(
                text(
                    """SELECT day,source_key,status,target,fetched,tried,started_at,requested_at,requested_count,discovered,inserted,
        duplicates,rejected,reason,pages,attempts,retry_at FROM ingestion_days WHERE company_id=:cid
        AND source_key=ANY(:keys) AND day BETWEEN :first AND :today ORDER BY day,source_key"""
                ),
                {**params, "first": first},
            )
        )
        .mappings()
        .all()
    )
    # Auxiliary feeds based on discovery time cannot certify publication dates.
    required = {s.key for s in sources if s.supports_date_windows and s.source_type != "gdelt"} or set(
        keys
    )
    states = defaultdict(list)
    for r in rows:
        if r.source_key in required:
            states[r.day].append(r.status)
    for values in states.values():
        values.extend(["pending"] * (len(required) - len(values)))
    counts = progress(first, today, states)
    edge = (
        bounds(date.fromisoformat(counts["contiguous_date"]), zone)[1]
        if counts["contiguous_date"]
        else None
    )
    stats = (
        (
            await db.execute(
                text("""SELECT count(*) AS eligible,
        count(*) FILTER(WHERE NOT archive) AS prior_total,
        count(*) FILTER(WHERE NOT archive AND finished IS NULL AND stage!='exhausted') AS prior_pending,
        count(*) FILTER(WHERE stage='complete') AS processed,
        count(*) FILTER(WHERE stage='skipped') AS skipped_processing,
        count(*) FILTER(WHERE finished IS NULL AND stage!='exhausted') AS processing_backlog,
        count(*) FILTER(WHERE stage='exhausted') AS processing_failed,
        count(*) FILTER(WHERE stage='retry') AS processing_retry,
        count(*) FILTER(WHERE stage IN ('extracting','intelligence') AND next_attempt>:now) AS processing_active,
        max(finished) FILTER(WHERE stage='complete') AS last_processed_at
        FROM recovery_processing WHERE company_id=:cid"""),
                dict(cid=company_id, now=now),
            )
        )
        .mappings()
        .one()
    )
    attempted = {r.day for r in rows if r.day < today and r.source_key in required and r.requested_at}
    outcomes = {
        r.day
        for r in rows
        if r.day < today
        and r.source_key in required
        and (
            r.fetched
            or r.status in UNAVAILABLE
            or r.status in ("failed", "retry_pending")
            and r.requested_at
        )
    }
    pending = stats.processing_backlog
    last = max((r.fetched for r in rows if r.fetched), default=None)
    active = next(
        (
            r.day
            for r in rows
            if r.status == "in_progress" and r.started_at and r.retry_at and r.retry_at > now
        ),
        None,
    )
    target = max((r.target for r in rows), default=None)
    gaps = counts["windows_total"] > counts["windows_done"]
    if active:
        activity = "recovering"
    elif stats.processing_active:
        activity = "processing"
    elif counts["retrying"]:
        activity = "retrying"
    elif counts["pending"]:
        activity = "pending"
    elif gaps:
        activity = "blocked"
    else:
        activity = "pending" if pending else "current"
    return {
        **counts,
        **dict(stats),
        "attempted": len(attempted),
        "attempted_retrying": sum(day_status(states[day]) == "retry_pending" for day in attempted),
        "outcomes": len(outcomes),
        "is_catching_up": gaps,
        "activity": activity,
        "company_id": company_id,
        "covered_through": edge.isoformat() if edge else None,
        "gap_seconds": int((now - edge).total_seconds()) if edge else None,
        "oldest_covered": bounds(first, zone)[0].isoformat(),
        "timezone": str(zone),
        "target": target,
        "recovering_date": active,
        "last_recovery_at": last,
        "processing_backlog": pending,
        "current_day": day_status(states[today]),
        "last_attempt": max((r.requested_at for r in rows if r.requested_at), default=None),
        **{
            key: sum(r[key] for r in rows)
            for key in ("discovered", "inserted", "duplicates", "rejected")
        },
        **(
            {"required_sources": sorted(required), "ledger": [dict(r) for r in rows]} if details else {}
        ),
    }


async def get_coverage_report(db, *, company_id, days=None, now=None):
    now = now or datetime.now(UTC)
    summary = await get_coverage_summary(db, company_id=company_id, now=now, details=True)
    zone = ZoneInfo(summary.get("timezone", "UTC"))
    today = now.astimezone(zone).date()
    days = days or settings.backfill_max_days
    start = today - timedelta(days=days - 1)
    counts = await db.execute(
        text("""SELECT (published_at AT TIME ZONE :zone)::date,count(*),count(t.id)
        FROM articles a LEFT JOIN article_triages t ON t.article_id=a.id AND t.company_id=a.company_id
        WHERE a.company_id=:cid AND published_at>=:start AND published_at<:now GROUP BY 1"""),
        dict(zone=str(zone), cid=company_id, start=bounds(start, zone)[0], now=now),
    )
    by_day = {day: (total, processed) for day, total, processed in counts}
    entries = defaultdict(list)
    for r in summary.pop("ledger", []):
        entries[r["day"]].append(r)
    coverage = []
    for i in range(days):
        day = start + timedelta(days=i)
        total, processed = by_day.get(day, (0, 0))
        required = summary.get("required_sources", [])
        states = [r["status"] for r in entries[day] if r["source_key"] in required]
        states.extend(["pending"] * (len(required) - len(states)))
        coverage.append(
            dict(
                date=day.isoformat(),
                article_count=total,
                processed_count=processed,
                status=day_status(states),
                sources=entries[day],
            )
        )
    checkpoints = await db.scalars(select(IngestionCheckpoint).filter_by(company_id=company_id))
    sources = [
        dict(
            source_key=c.source_key,
            status=c.status,
            windows_total=c.windows_total,
            windows_done=c.windows_done,
            covered_through=c.covered_through.isoformat() if c.covered_through else None,
            backfill_floor=c.backfill_floor.isoformat() if c.backfill_floor else None,
            last_success_at=c.last_success_at.isoformat() if c.last_success_at else None,
        )
        for c in checkpoints
    ]
    return dict(company_id=company_id, days=days, sources=sources, coverage=coverage, summary=summary)
