import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.celery_session import CeleryAsyncSessionLocal
from app.models.ingestion_run import IngestionRun
from app.services.article_recovery_service import queue_incomplete_active_articles

logger = logging.getLogger(__name__)


@celery_app.task(
    name="system.health_check",
)
def health_check_task() -> dict:
    return {
        "status": "ok",
        "worker": "celery",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
    }


async def _run_stale_feed_watchdog():
    async with CeleryAsyncSessionLocal() as db:
        now = datetime.now(timezone.utc)
        stale_cutoff = now - timedelta(minutes=15)

        # Clean up any stuck 'processing' runs left by crashed workers
        await db.execute(
            update(IngestionRun)
            .where(
                IngestionRun.status == "processing",
                IngestionRun.completed_at.is_(None),
                IngestionRun.started_at < stale_cutoff,
            )
            .values(status="failed", completed_at=now)
        )
        await db.commit()

        latest_run = await db.scalar(
            select(IngestionRun).order_by(IngestionRun.started_at.desc()).limit(1)
        )

        is_stale = False
        if latest_run is None:
            is_stale = True
        elif latest_run.completed_at is None:
            if (now - latest_run.started_at).total_seconds() > 900:
                is_stale = True
        else:
            if (now - latest_run.completed_at).total_seconds() > 900:
                is_stale = True

        if is_stale:
            logger.warning("Feed appears stale. Initiating throttled recovery queue.")
            await queue_incomplete_active_articles(
                db,
                limit=settings.backfill_process_per_hour,
                backfill=True,
            )


@celery_app.task(
    name="system.stale_feed_watchdog",
)
def stale_feed_watchdog_task() -> dict:
    asyncio.run(_run_stale_feed_watchdog())
    return {"status": "ok"}
