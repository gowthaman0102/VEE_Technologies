import asyncio

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.celery_session import (
    CeleryAsyncSessionLocal,
)
from app.services.article_embedding_service import (
    embed_article_by_id,
)
from app.services.article_processing_service import (
    process_article_by_id,
)


async def _process_article_pipeline(
    *,
    article_id: int,
    company_id: int,
    backfill: bool = False,
) -> dict:
    async with CeleryAsyncSessionLocal() as db:
        from sqlalchemy import text
        from sqlalchemy.ext.asyncio import AsyncSession

        if isinstance(db, AsyncSession):
            if not await db.scalar(
                text("SELECT 1 FROM articles WHERE id=:id AND company_id=:cid"),
                {"id": article_id, "cid": company_id},
            ):
                return {"status": "not_found"}
            if backfill and await db.scalar(
                text("SELECT 1 FROM recovery_processing WHERE article_id=:id AND finished IS NOT NULL"),
                {"id": article_id},
            ):
                return {"status": "already_processed"}
            await db.commit()
        result = await process_article_by_id(
            db,
            article_id=article_id,
        )

        if result is None:
            return {
                "article_id": article_id,
                "company_id": company_id,
                "status": "not_found",
                "embedding_status": "not_run",
                "intelligence_queued": False,
            }

        if backfill and result.status == "skipped" and isinstance(db, AsyncSession):
            await db.execute(
                text(
                    "UPDATE recovery_processing SET finished=now(),stage='skipped' WHERE article_id=:id AND company_id=:cid"
                ),
                {"id": article_id, "cid": company_id},
            )
            await db.commit()
        embedding_result = None

        if result.status == "success":
            embedding_result = await embed_article_by_id(
                db,
                article_id=article_id,
            )

    intelligence_queued = False

    if (
        result.status == "success"
        and embedding_result is not None
        and embedding_result.status == "success"
    ):
        if backfill:
            celery_app.send_task(
                "intelligence.process_backfill_article",
                args=[
                    article_id,
                    company_id,
                ],
                queue=settings.backfill_queue_name,
            )
        else:
            celery_app.send_task(
                "intelligence.process_article",
                args=[
                    article_id,
                    company_id,
                ],
            )

        intelligence_queued = True

    return {
        "article_id": result.article_id,
        "company_id": company_id,
        "status": result.status,
        "duplicate_of_id": (result.duplicate_of_id),
        "content_hash": (result.content_hash),
        "error": result.error,
        "embedding_status": (embedding_result.status if embedding_result is not None else "not_run"),
        "embedding_model": (embedding_result.model if embedding_result is not None else None),
        "embedding_error": (embedding_result.error if embedding_result is not None else None),
        "intelligence_queued": (intelligence_queued),
    }


@celery_app.task(
    bind=True,
    name="processing.process_article",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
)
def process_article_pipeline_task(
    self,
    article_id: int,
    company_id: int,
) -> dict:
    return asyncio.run(
        _process_article_pipeline(
            article_id=article_id,
            company_id=company_id,
        )
    )


@celery_app.task(
    bind=True,
    name="processing.process_backfill_article",
    rate_limit=f"{settings.backfill_process_per_hour}/h",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=120,
    retry_jitter=True,
    max_retries=4,
)
def process_backfill_article_pipeline_task(
    self,
    article_id: int,
    company_id: int,
) -> dict:
    return asyncio.run(_resume_recovery(article_id, company_id))


def failure_reason(error):
    message = str(error).lower()
    for term, reason in (
        ("ground", "ungrounded_evidence"),
        ("evidence", "ungrounded_evidence"),
        ("company name", "company_mismatch"),
        ("schema", "invalid_schema"),
        ("json", "invalid_json"),
        ("embedding", "embedding_failed"),
        ("content", "insufficient_content"),
        ("extract", "extraction_failed"),
    ):
        if term in message:
            return reason
    return "timeout" if "timeout" in type(error).__name__.lower() else "pipeline_error"


async def _resume_recovery(article_id, company_id):
    """One bounded delivery. Durable retries are scheduled by the existing coordinator."""
    from sqlalchemy import text
    from app.tasks.intelligence_tasks import _process_backfill_article_intelligence

    params = dict(id=article_id, cid=company_id)
    async with CeleryAsyncSessionLocal() as db:
        row = (
            await db.execute(
                text("""UPDATE recovery_processing p SET stage='extracting',
            started_at=now(),attempts=attempts+1,next_attempt=now()+interval '15 minutes'
            FROM articles a WHERE p.article_id=:id AND p.company_id=:cid AND p.finished IS NULL
            AND p.stage IN ('queued','pending') AND a.id=p.article_id AND a.company_id=:cid
            RETURNING p.attempts,a.extraction_status,a.embedding IS NOT NULL"""),
                params,
            )
        ).first()
        await db.commit()
        if not row:
            return {"status": "stale"}
        attempt, extraction, embedded = row
        params["attempt"] = attempt
        try:
            if extraction != "success":
                result = await process_article_by_id(db, article_id=article_id)
                if result and result.status == "skipped":
                    await db.execute(
                        text(
                            """UPDATE recovery_processing SET finished=now(),stage='skipped',
                        failure='duplicate_or_ineligible' WHERE article_id=:id AND company_id=:cid AND attempts=:attempt"""
                        ),
                        params,
                    )
                    await db.commit()
                    return {"status": "skipped"}
                if not result or result.status != "success":
                    raise ValueError("extraction failed")
                embedded = False
            if not embedded:
                embedding = await embed_article_by_id(db, article_id=article_id)
                if not embedding or embedding.status != "success":
                    raise ValueError("embedding failed")
            changed = await db.execute(
                text("""UPDATE recovery_processing SET stage='intelligence'
                WHERE article_id=:id AND company_id=:cid AND attempts=:attempt AND finished IS NULL"""),
                params,
            )
            await db.commit()
            if not changed.rowcount:
                return {"status": "stale"}
            return await _process_backfill_article_intelligence(
                article_id=article_id, company_id=company_id
            )
        except Exception as error:
            await db.rollback()
            reason = failure_reason(error)
            stage = (
                "exhausted"
                if attempt >= settings.recovery_retry_limit or reason == "company_mismatch"
                else "retry"
            )
            await db.execute(
                text("""UPDATE recovery_processing SET stage=:stage,failure=:reason,
                failed_at=now(),next_attempt=now()+make_interval(secs=>CAST(:delay AS double precision))
                WHERE article_id=:id AND company_id=:cid AND attempts=:attempt AND finished IS NULL"""),
                dict(**params, stage=stage, reason=reason, delay=60 * 2 ** min(6, attempt)),
            )
            await db.commit()
            return {"status": stage, "reason": reason}
