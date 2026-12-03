import logging
from datetime import datetime, timezone
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.session import get_db
from app.models.ingestion_run import IngestionRun
from app.models.article import Article
from app.models.article_triage import ArticleTriage
from app.services.active_company_profile_service import get_active_company_profile
from app.services.ingestion_catchup_service import get_coverage_summary

router = APIRouter(prefix="/live", tags=["Live"])
logger = logging.getLogger(__name__)


def _format_sse(event: str, data: str) -> str:
    return f"event: {event}\ndata: {data}\n\n"


@router.post("/refresh", status_code=status.HTTP_202_ACCEPTED)
async def request_live_refresh() -> dict[str, str]:
    task = celery_app.send_task(
        "ingestion.live_poll",
        expires=settings.live_ingestion_interval_seconds,
    )
    return {"status": "queued", "task_id": task.id}


@router.get("/status")
async def get_live_status(db: AsyncSession = Depends(get_db)):
    now = datetime.now(timezone.utc)
    profile = await get_active_company_profile(db)
    if not profile:
        return {
            "server_time": now.isoformat(),
            "status": "offline",
            "last_poll_started_at": None,
            "last_poll_completed_at": None,
            "last_successful_poll_at": None,
            "last_article_inserted_at": None,
            "last_article_processed_at": None,
            "last_run": {
                "collected": 0,
                "inserted": 0,
                "skipped": 0,
                "failures": 0,
            },
            "processing": {
                "processed_total": 0,
                "pending": 0,
            },
            "coverage": None,
            "data_version": 0,
        }

    company_id = profile.company_id
    
    last_run = await db.scalar(
        select(IngestionRun)
        .where(IngestionRun.company_id == company_id)
        .order_by(IngestionRun.started_at.desc())
        .limit(1)
    )
    
    last_successful = await db.scalar(
        select(IngestionRun)
        .where(IngestionRun.company_id == company_id, IngestionRun.status == "completed")
        .order_by(IngestionRun.started_at.desc())
        .limit(1)
    )
    
    last_article = await db.scalar(
        select(Article.collected_at)
        .where(Article.company_id == company_id)
        .order_by(Article.id.desc())
        .limit(1)
    )
    
    last_processed = await db.scalar(
        select(ArticleTriage.created_at)
        .where(ArticleTriage.company_id == company_id)
        .order_by(ArticleTriage.id.desc())
        .limit(1)
    )

    coverage = None
    if isinstance(db, AsyncSession):
        coverage = await get_coverage_summary(db, company_id=company_id, now=now)

    status = "offline"

    if coverage and coverage.get("is_catching_up"):
        status = "catching_up"
    elif last_run:
        if (
            last_run.status == "completed"
            and last_run.completed_at
            and (now - last_run.completed_at).total_seconds() < 900
        ):
            status = "live"
        elif (
            last_run.status == "processing"
            and not last_run.completed_at
            and (now - last_run.started_at).total_seconds() < 900
        ):
            status = "processing"
        else:
            status = "delayed"

    covered_dt = None
    if coverage and coverage.get("covered_through"):
        try:
            covered_dt = datetime.fromisoformat(coverage["covered_through"])
        except ValueError:
            covered_dt = None

    # Compute a quick data version based on max timestamps
    max_ts = max(
        filter(None, [
            last_article,
            last_processed,
            last_run.completed_at if last_run else None,
            covered_dt,
        ]),
        default=datetime.fromtimestamp(0, timezone.utc),
    )

    coverage_payload = (
        {
            "covered_through": coverage["covered_through"],
            "gap_seconds": coverage["gap_seconds"],
            "oldest_covered": coverage["oldest_covered"],
            "windows_total": coverage["windows_total"],
            "windows_done": coverage["windows_done"],
        }
        if coverage is not None
        else None
    )

    return {
        "server_time": now.isoformat(),
        "status": status,
        "coverage": coverage_payload,
        "last_poll_started_at": last_run.started_at.isoformat() if last_run else None,
        "last_poll_completed_at": last_run.completed_at.isoformat() if last_run and last_run.completed_at else None,
        "last_successful_poll_at": last_successful.completed_at.isoformat() if last_successful and last_successful.completed_at else None,
        "last_article_inserted_at": last_article.isoformat() if last_article else None,
        "last_article_processed_at": last_processed.isoformat() if last_processed else None,
        "last_run": {
            "collected": last_run.total_collected if last_run else 0,
            "inserted": last_run.total_inserted if last_run else 0,
            "skipped": last_run.total_skipped if last_run else 0,
            "failures": last_run.failure_count if last_run else 0,
        },
        "processing": {
            "processed_total": 0,  # We can calculate this, but status is lightweight
            "pending": 0,
        },
        "data_version": int(max_ts.timestamp())
    }

@router.get("/stream")
async def live_stream():
    import json
    
    async def event_generator() -> AsyncGenerator[str, None]:
        # Connect to redis pubsub
        import redis.asyncio as redis
        from app.core.config import settings
        
        redis_client = redis.from_url(settings.redis_url)
        pubsub = redis_client.pubsub()
        await pubsub.subscribe("nova:live_events")
        
        try:
            while True:
                # Poll pubsub
                message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
                if message:
                    try:
                        data = json.loads(message["data"])
                        event = data.get("type", "update")
                        payload = data.get("payload", {})
                        yield _format_sse(event, json.dumps(payload))
                    except (TypeError, ValueError):
                        logger.exception("Could not decode a live-feed event")
                
                # Yield heartbeat every 2 seconds if no other messages
                yield _format_sse("heartbeat", json.dumps({"timestamp": datetime.now(timezone.utc).isoformat()}))
        finally:
            await pubsub.unsubscribe("nova:live_events")
            await redis_client.close()

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )
