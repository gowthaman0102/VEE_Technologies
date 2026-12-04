import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.celery_session import CeleryAsyncSessionLocal
from app.ingestion.filters import ensure_utc
from app.models.company import Company
from app.models.generated_report import GeneratedReport
from app.models.report_schedule import ReportSchedule
from app.services.report_schedule_service import calculate_next_run_at
from app.services.report_service import generate_report_batch


logger = logging.getLogger(__name__)


def _scheduled_report_period(
    report_type: str,
    *,
    now: datetime | None = None,
) -> tuple[datetime, datetime]:
    current = now or datetime.now(timezone.utc)

    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    else:
        current = current.astimezone(timezone.utc)

    today_start = current.replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    if report_type == "daily":
        end = today_start
        start = end - timedelta(days=1)
        return start, end

    if report_type == "weekly":
        end = today_start - timedelta(days=today_start.weekday())
        start = end - timedelta(days=7)
        return start, end

    if report_type == "monthly":
        end = today_start.replace(day=1)
        if end.month == 1:
            start = end.replace(year=end.year - 1, month=12)
        else:
            start = end.replace(month=end.month - 1)
        return start, end

    raise ValueError(
        f"Unsupported scheduled report type: {report_type}"
    )


def _step_previous_period(
    report_type: str,
    period_start: datetime,
) -> tuple[datetime, datetime]:
    start_utc = ensure_utc(period_start)
    if report_type == "daily":
        return start_utc - timedelta(days=1), start_utc
    if report_type == "weekly":
        return start_utc - timedelta(days=7), start_utc
    if report_type == "monthly":
        if start_utc.month == 1:
            prev_start = start_utc.replace(year=start_utc.year - 1, month=12, day=1)
        else:
            prev_start = start_utc.replace(month=start_utc.month - 1, day=1)
        return prev_start, start_utc
    raise ValueError(f"Unsupported scheduled report type: {report_type}")


def enumerate_missed_periods(
    report_type: str,
    since: datetime,
    now: datetime,
    *,
    max_periods: int,
) -> list[tuple[datetime, datetime]]:
    """Return completed scheduled periods (newest-first) ending after `since`, capped at `max_periods`."""
    if max_periods <= 0:
        return []
    since_utc = ensure_utc(since)
    now_utc = ensure_utc(now)

    p_start, p_end = _scheduled_report_period(report_type, now=now_utc)
    periods: list[tuple[datetime, datetime]] = []
    while p_end > since_utc and len(periods) < max_periods:
        periods.append((p_start, p_end))
        p_start, p_end = _step_previous_period(report_type, p_start)
    return periods


async def _report_exists_for_period(
    db,
    *,
    company_id: int,
    report_type: str,
    report_scope: str,
    period_start: datetime,
    period_end: datetime,
    schedule_id: int | None = None,
) -> bool:
    statement = (
        select(GeneratedReport.id)
        .where(
            GeneratedReport.company_id == company_id,
            GeneratedReport.report_type == report_type,
            GeneratedReport.report_scope == report_scope,
            GeneratedReport.period_start == period_start,
            GeneratedReport.period_end == period_end,
            GeneratedReport.status == "success",
        )
        .limit(1)
    )
    if schedule_id is not None:
        statement = statement.where(GeneratedReport.schedule_id == schedule_id)
    existing_id = await db.scalar(statement)
    return existing_id is not None


async def generate_missed_scheduled_reports(
    db=None,
    *,
    now: datetime | None = None,
    max_daily: int | None = None,
    max_weekly: int | None = None,
    max_monthly: int | None = None,
    generate_fn=None,
) -> dict:
    current = ensure_utc(now if now is not None else datetime.now(timezone.utc))
    caps = (
        ("daily", max_daily if max_daily is not None else settings.missed_report_max_daily),
        ("weekly", max_weekly if max_weekly is not None else settings.missed_report_max_weekly),
        ("monthly", max_monthly if max_monthly is not None else settings.missed_report_max_monthly),
    )
    batch_fn = generate_fn or generate_report_batch
    generated_batch_ids: list[str] = []
    skipped_existing = 0

    async def _run(session) -> None:
        nonlocal skipped_existing
        companies = list(
            (
                await session.execute(
                    select(Company).where(Company.is_active.is_(True))
                )
            )
            .scalars()
            .all()
        )
        for company in companies:
            for report_type, cap in caps:
                last_end = await session.scalar(
                    select(func.max(GeneratedReport.period_end)).where(
                        GeneratedReport.company_id == company.id,
                        GeneratedReport.report_type == report_type,
                        GeneratedReport.report_scope == "standard",
                        GeneratedReport.status == "success",
                    )
                )
                since = (
                    ensure_utc(last_end)
                    if last_end is not None
                    else current - timedelta(days=settings.backfill_max_days)
                )
                periods = enumerate_missed_periods(
                    report_type,
                    since,
                    current,
                    max_periods=cap,
                )
                for p_start, p_end in periods:
                    if await _report_exists_for_period(
                        session,
                        company_id=company.id,
                        report_type=report_type,
                        report_scope="standard",
                        period_start=p_start,
                        period_end=p_end,
                    ):
                        skipped_existing += 1
                        continue
                    try:
                        records = await batch_fn(
                            session,
                            company_id=company.id,
                            report_type=report_type,
                            period_start=p_start,
                            period_end=p_end,
                            time_mode="media",
                            send_email=False,
                        )
                        if records:
                            generated_batch_ids.append(records[0].batch_id)
                    except Exception:
                        await session.rollback()
                        logger.exception(
                            "Missed %s report catch-up failed for company %s (%s..%s)",
                            report_type,
                            company.id,
                            p_start.isoformat(),
                            p_end.isoformat(),
                        )

    if db is not None:
        await _run(db)
    else:
        async with CeleryAsyncSessionLocal() as session:
            await _run(session)

    return {
        "generated_batch_ids": generated_batch_ids,
        "count": len(generated_batch_ids),
        "skipped_existing": skipped_existing,
    }


async def _generate_scheduled_reports(
    report_type: str,
) -> dict:
    start, end = _scheduled_report_period(report_type)

    generated_batch_ids = []

    async with CeleryAsyncSessionLocal() as db:
        companies = list(
            (
                await db.execute(
                    select(Company).where(Company.is_active.is_(True))
                )
            ).scalars().all()
        )
        for company in companies:
            try:
                if hasattr(db, "scalar") and await _report_exists_for_period(
                    db,
                    company_id=company.id,
                    report_type=report_type,
                    report_scope="standard",
                    period_start=start,
                    period_end=end,
                ):
                    continue
                records = await generate_report_batch(
                    db,
                    company_id=company.id,
                    report_type=report_type,
                    period_start=start,
                    period_end=end,
                    time_mode="media",
                )
                if records:
                    generated_batch_ids.append(records[0].batch_id)
            except Exception:
                await db.rollback()
                continue

    return {
        "generated_batch_ids": generated_batch_ids,
        "count": len(generated_batch_ids),
    }


@celery_app.task(name="reports.generate_daily")
def generate_daily_reports_task() -> dict:
    return asyncio.run(_generate_scheduled_reports("daily"))


@celery_app.task(name="reports.generate_weekly")
def generate_weekly_reports_task() -> dict:
    return asyncio.run(_generate_scheduled_reports("weekly"))


@celery_app.task(name="reports.generate_monthly")
def generate_monthly_reports_task() -> dict:
    return asyncio.run(_generate_scheduled_reports("monthly"))


@celery_app.task(name="reports.catch_up_missed")
def catch_up_missed_reports_task() -> dict:
    return asyncio.run(generate_missed_scheduled_reports())


async def _run_due_report_schedules() -> dict:
    now = datetime.now(timezone.utc)
    generated_batch_ids = []
    async with CeleryAsyncSessionLocal() as db:
        due = list((await db.execute(
            select(ReportSchedule)
            .where(
                ReportSchedule.is_active.is_(True),
                ReportSchedule.next_run_at <= now,
            )
            .order_by(ReportSchedule.next_run_at)
            .with_for_update(skip_locked=True)
            .limit(100)
        )).scalars().all())

        schedules = []
        for schedule in due:
            schedules.append({
                "id": schedule.id,
                "company_id": schedule.company_id,
                "name": schedule.name,
                "report_type": schedule.report_type,
                "time_mode": schedule.time_mode,
                "report_scope": schedule.report_scope,
                "business_impact_category": schedule.business_impact_category,
                "report_template": schedule.report_template,
                "formats": list(schedule.formats),
                "custom_period_days": schedule.custom_period_days,
                "last_run_at": schedule.last_run_at,
                "next_run_at": schedule.next_run_at,
            })
            schedule.next_run_at = calculate_next_run_at(
                report_type=schedule.report_type,
                run_time_utc=schedule.run_time_utc,
                now=now,
                day_of_week=schedule.day_of_week or 0,
                day_of_month=schedule.day_of_month or 1,
            )
        await db.commit()

        cap_map = {
            "daily": settings.missed_report_max_daily,
            "weekly": settings.missed_report_max_weekly,
            "monthly": settings.missed_report_max_monthly,
        }

        for spec in schedules:
            try:
                if spec["report_type"] == "custom":
                    periods = [
                        (
                            now - timedelta(days=spec["custom_period_days"]),
                            now,
                        )
                    ]
                else:
                    since = spec["last_run_at"] or (
                        spec["next_run_at"] - timedelta(days=1)
                    )
                    periods = enumerate_missed_periods(
                        spec["report_type"],
                        since,
                        now,
                        max_periods=cap_map.get(spec["report_type"], 7),
                    )
                    if not periods:
                        periods = [
                            _scheduled_report_period(spec["report_type"], now=now)
                        ]

                for start, end in periods:
                    if await _report_exists_for_period(
                        db,
                        company_id=spec["company_id"],
                        report_type=spec["report_type"],
                        report_scope=spec["report_scope"],
                        period_start=start,
                        period_end=end,
                        schedule_id=spec["id"],
                    ):
                        continue
                    is_stale = (now - ensure_utc(end)) > timedelta(hours=24)
                    records = await generate_report_batch(
                        db,
                        company_id=spec["company_id"],
                        report_type=spec["report_type"],
                        period_start=start,
                        period_end=end,
                        time_mode=spec["time_mode"],
                        report_scope=spec["report_scope"],
                        business_impact_category=spec["business_impact_category"],
                        report_template=spec["report_template"],
                        include_details=spec["report_template"] == "detailed",
                        formats=spec["formats"],
                        schedule_id=spec["id"],
                        send_email=not is_stale,
                    )
                    if records:
                        generated_batch_ids.append(records[0].batch_id)

                schedule = await db.get(ReportSchedule, spec["id"])
                if schedule is not None:
                    schedule.last_run_at = now
                    await db.commit()
            except Exception:
                await db.rollback()
                logger.exception(
                    "Scheduled report failed for schedule %s (%s)",
                    spec["id"],
                    spec["name"],
                )

    return {"generated_batch_ids": generated_batch_ids, "count": len(generated_batch_ids)}


@celery_app.task(name="reports.run_due_schedules")
def run_due_report_schedules_task() -> dict:
    return asyncio.run(_run_due_report_schedules())
