import logging
from datetime import datetime, timezone
from typing import AsyncGenerator

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.session import get_db
from app.models.ingestion_run import IngestionRun
from app.models.article import Article
from app.models.risk_assessment import RiskAssessment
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
async def get_live_status(db: AsyncSession = Depends(get_db), company_id: int | None = None):
    now = datetime.now(timezone.utc)
    profile = await get_active_company_profile(db, company_id) if company_id is not None else await get_active_company_profile(db)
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

    risk_update = None
    coverage = None
    if isinstance(db, AsyncSession):
        risk_update = await db.scalar(select(func.max(RiskAssessment.updated_at)).where(RiskAssessment.company_id == company_id))
        coverage = await get_coverage_summary(db, company_id=company_id, now=now)

    status = "offline"

    if coverage and coverage.get("is_catching_up"):
        status = "catching_up"
    elif coverage and coverage.get("processing_backlog"):
        status = "processing"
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
            covered_dt, risk_update,
        ]),
        default=datetime.fromtimestamp(0, timezone.utc),
    )

    processed = pending = 0
    latest = None
    if isinstance(db, AsyncSession):
        processed, pending, latest = (await db.execute(_processing_summary(company_id))).one()

    return {
        "server_time": now.isoformat(),
        "status": status,
        "coverage": coverage,
        "company_id": company_id,
        "latest_publication": latest,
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
            "processed_total": processed,
            "pending": pending,
        },
        "risk_version": risk_update.isoformat() if risk_update else None,
        "data_version": int(max_ts.timestamp())
    }


def _processing_summary(company_id: int):
    # Legacy articles can have a company-specific triage but no owner. Count
    # these as processed without subtracting them from owned pending articles.
    triaged = select(ArticleTriage.id).where(
        ArticleTriage.article_id == Article.id,
        ArticleTriage.company_id == company_id,
    ).exists()
    owned = Article.company_id == company_id
    return select(
        func.count().filter(triaged),
        func.count().filter(owned & ~triaged),
        func.max(Article.published_at).filter(owned),
    ).select_from(Article).where(owned | Article.company_id.is_(None))

@router.get("/stream")
async def live_stream():
    import json
    
    async def event_generator() -> AsyncGenerator[str, None]:
        # Connect to redis pubsub
        import redis.asyncio as redis
        from app.core.config import settings
        
        async with redis.from_url(settings.redis_url) as redis_client, redis_client.pubsub() as pubsub:
            await pubsub.subscribe("nova:live_events")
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

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream"
    )
