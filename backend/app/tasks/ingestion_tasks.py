import asyncio
import logging
from uuid import uuid4
from datetime import datetime, timedelta, timezone

import redis.asyncio as redis
from celery.signals import worker_ready
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.celery_app import celery_app
from app.core.config import settings
from app.db.celery_session import CeleryAsyncSessionLocal
from app.ingestion.filters import ensure_utc
from app.ingestion.multi_runner import run_sources
from app.ingestion.sources import get_enabled_sources, resolve_runtime_sources
from app.models.ingestion_run import IngestionRun
from app.services.active_company_profile_service import get_active_company_profile
from app.services.client_configuration_service import get_client_config
from sqlalchemy import select, text
from app.models.company import Company
from app.services.ingestion_catchup_service import (
    claim,
    configured,
    get_or_create_checkpoint,
    reconcile,
    recover,
)
from app.services.live_feed_service import publish_live_event

logger = logging.getLogger(__name__)


async def _release_owned_lock(client, key, token):
    # A slow task may finish after its lease expires and another task acquires it.
    await client.eval(
        "if redis.call('get', KEYS[1]) == ARGV[1] then "
        "return redis.call('del', KEYS[1]) else return 0 end",
        1,
        key,
        token,
    )


async def _get_ingestion_sources(db, company_id: int):
    try:
        config = await get_client_config(db, company_id)
    except AttributeError:
        # Keep lightweight task tests and older task callers compatible.
        return get_enabled_sources()
    return resolve_runtime_sources(
        config,
        include_gdelt=settings.gdelt_enabled,
        include_newsapi=settings.newsapi_enabled,
        newsapi_api_key=settings.newsapi_api_key,
    )


async def _run_live_ingestion(company_id=None) -> dict:
    async with CeleryAsyncSessionLocal() as db:
        profile = (
            await get_active_company_profile(db, company_id)
            if company_id
            else await get_active_company_profile(db)
        )
        if profile is None:
            raise RuntimeError("No active company configured")

        company_id = profile.company_id
        lock_key = f"nova:ingestion:lock:{company_id}"
        is_real_db = isinstance(db, AsyncSession)

        redis_client = redis.from_url(settings.redis_url)
        token = uuid4().hex
        acquired = False
        acquired_source_locks: list[str] = []
        try:
            acquired = await redis_client.set(lock_key, token, nx=True, ex=240)
            if not acquired:
                return {"status": "skipped", "reason": "lock_active"}

            sources = await _get_ingestion_sources(db, company_id)

            run = IngestionRun(
                company_id=company_id,
                started_at=datetime.now(timezone.utc),
                status="processing",
            )
            db.add(run)
            await db.commit()
            await db.refresh(run)

            await publish_live_event("ingestion_started", company_id)

            try:
                now = datetime.now(timezone.utc)
                max_age_days = settings.effective_live_max_age_days
                per_source_limit = settings.live_per_source_limit

                if not is_real_db:
                    results = await run_sources(
                        db=db,
                        sources=sources,
                        newsapi_api_key=settings.newsapi_api_key,
                        newsapi_base_url=settings.newsapi_base_url,
                        per_source_limit=per_source_limit,
                        max_age_days=max_age_days,
                    )
                else:
                    results = []
                    floor_dt = now - timedelta(days=max_age_days)
                    for source in sources:
                        pause = f"nova:archive:pause:{source.source_type}"
                        if await redis_client.exists(pause):
                            continue
                        source_lock = f"nova:ingestion:lock:{company_id}:{source.key}"
                        src_acquired = await redis_client.set(source_lock, token, nx=True, ex=240)
                        if not src_acquired:
                            logger.info(
                                "Skipping live poll for %s; catch-up/source lock active",
                                source.key,
                            )
                            continue
                        acquired_source_locks.append(source_lock)

                        cp = await get_or_create_checkpoint(db, company_id, source.key)
                        since = max(floor_dt, now - timedelta(hours=24))
                        if cp.last_success_at:
                            since = max(
                                since,
                                ensure_utc(cp.last_success_at)
                                - timedelta(minutes=settings.live_overlap_minutes),
                            )
                        await db.commit()
                        src_results = await run_sources(
                            db=db,
                            sources=[source],
                            company_id=company_id,
                            newsapi_api_key=settings.newsapi_api_key,
                            newsapi_base_url=settings.newsapi_base_url,
                            per_source_limit=per_source_limit,
                            max_age_days=max_age_days,
                            since=since,
                            until=now,
                            gdelt_min_interval_seconds=settings.gdelt_min_request_interval_seconds,
                        )
                        src_res = src_results[0]
                        results.append(src_res)
                        if (
                            source.source_type == "gdelt"
                            and "rate limit"
                            in str(src_res.error or getattr(src_res, "warning", "")).lower()
                        ):
                            await redis_client.set(pause, token, nx=True, ex=600)

                        if src_res.error:
                            cp.last_error = src_res.error
                        elif getattr(src_res, "warning", None):
                            cp.last_error = src_res.warning
                        else:
                            cp.last_success_at = now
                            cp.last_error = None
                        await db.commit()
                        # Do not keep one provider blocked during unrelated requests.
                        await _release_owned_lock(redis_client, source_lock, token)
                        acquired_source_locks.remove(source_lock)

                inserted_article_ids = [
                    article_id for result in results for article_id in result.inserted_article_ids
                ]

                if is_real_db and inserted_article_ids:
                    try:
                        from app.services.article_embedding_service import ensure_articles_embedded

                        await ensure_articles_embedded(db, inserted_article_ids)
                    except Exception:
                        logger.warning("Failed immediate live-feed embedding", exc_info=True)

                for article_id in inserted_article_ids:
                    celery_app.send_task(
                        "processing.process_article",
                        args=[article_id, company_id],
                    )

                source_results = [
                    {
                        "source_key": result.source_key,
                        "source_name": result.source_name,
                        "collected": result.collected,
                        "inserted": result.inserted,
                        "skipped": result.skipped,
                        "error": result.error,
                        "warning": getattr(result, "warning", None),
                    }
                    for result in results
                ]

                run.completed_at = datetime.now(timezone.utc)
                run.status = (
                    "completed"
                    if any(not item["error"] and not item["warning"] for item in source_results)
                    else "failed"
                )
                run.total_collected = sum(item["collected"] for item in source_results)
                run.total_inserted = sum(item["inserted"] for item in source_results)
                run.total_skipped = sum(item["skipped"] for item in source_results)
                run.failure_count = sum(1 for item in source_results if item["error"] is not None)
                run.source_metadata = {"sources": source_results}

                await db.commit()

                if inserted_article_ids:
                    await publish_live_event(
                        "article_inserted",
                        company_id,
                        {"count": len(inserted_article_ids)},
                    )
                await publish_live_event(
                    "ingestion_completed",
                    company_id,
                    {"inserted": run.total_inserted},
                )

                return {
                    "sources": source_results,
                    "total_collected": run.total_collected,
                    "total_inserted": run.total_inserted,
                    "total_skipped": run.total_skipped,
                    "inserted_article_ids": inserted_article_ids,
                    "processing_tasks_queued": len(inserted_article_ids),
                    "failures": run.failure_count,
                }
            except Exception as e:
                run.completed_at = datetime.now(timezone.utc)
                run.status = "failed"
                await db.commit()
                raise e
        finally:
            for src_lock in acquired_source_locks:
                await _release_owned_lock(redis_client, src_lock, token)
            if acquired:
                await _release_owned_lock(redis_client, lock_key, token)
            await redis_client.close()


async def _companies():
    async with CeleryAsyncSessionLocal() as db:
        return list(
            await db.scalars(select(Company.id).where(Company.is_active.is_(True)).order_by(Company.id))
        )


async def _dispatch_processing(db, cid):
    # Serialize reservations for one company across simultaneous watchdogs.
    if not await db.scalar(text("SELECT pg_try_advisory_xact_lock(88713,:cid)"), {"cid": cid}):
        return
    # Leave live work alone for its normal retry window. Only enqueue owned, incomplete records.
    await db.execute(
        text("""INSERT INTO recovery_processing(article_id,company_id,day,archive)
        SELECT a.id,a.company_id,(coalesce(a.published_at,a.collected_at) AT TIME ZONE 'UTC')::date,false
        FROM articles a WHERE a.company_id=:cid AND a.collected_at < now()-interval '1 hour'
          AND a.extraction_status IN ('pending','failed','success')
          AND NOT EXISTS (SELECT 1 FROM recovery_processing p WHERE p.article_id=a.id)
          AND NOT EXISTS (SELECT 1 FROM risk_insights r WHERE r.article_id=a.id AND r.company_id=:cid)
        ORDER BY a.collected_at,a.id LIMIT 200 ON CONFLICT DO NOTHING"""),
        {"cid": cid},
    )
    rows = (
        (
            await db.execute(
                text("""WITH ranked AS (
            SELECT article_id,archive,row_number() OVER
              (PARTITION BY archive ORDER BY
                CASE WHEN stage IN ('extracting','intelligence','queued') THEN 0
                     WHEN stage='retry' THEN 1 ELSE 2 END,
                next_attempt,article_id) AS position
            FROM recovery_processing WHERE company_id=:cid AND finished IS NULL
            AND stage!='exhausted' AND next_attempt<=now()
        ), due AS (
            SELECT p.article_id FROM recovery_processing p JOIN ranked r USING(article_id)
            ORDER BY r.position, (r.archive IS NOT DISTINCT FROM (
                SELECT archive FROM recovery_processing WHERE company_id=:cid AND dispatched_at IS NOT NULL
                ORDER BY dispatched_at DESC,article_id DESC LIMIT 1)),p.article_id
            LIMIT (SELECT greatest(0,CAST(:capacity AS integer)-count(*)) FROM recovery_processing WHERE company_id=:cid
                AND finished IS NULL AND stage IN ('queued','extracting','intelligence') AND next_attempt>now()) FOR UPDATE OF p SKIP LOCKED)
        UPDATE recovery_processing SET stage='queued',dispatched_at=now(),next_attempt=now()+interval '15 minutes'
        WHERE article_id IN (SELECT article_id FROM due) RETURNING article_id"""),
                {"cid": cid, "capacity": max(1, min(12, settings.recovery_dispatch_limit))},
            )
        )
        .scalars()
        .all()
    )
    await db.commit()
    for article_id in rows:
        celery_app.send_task(
            "processing.process_backfill_article",
            args=[article_id, cid],
            queue=settings.backfill_queue_name,
            expires=840,
            priority=6,
        )


async def _run_catch_up(*, days=None, source_keys=None, company_id=None):
    queued = []
    ids = await _companies()
    # Rotate the first tenant so the shared provider cooldown cannot starve others.
    if ids:
        offset = int(
            datetime.now(timezone.utc).timestamp() // max(15, settings.recovery_interval_seconds)
        ) % len(ids)
        ids = ids[offset:] + ids[:offset]
    for cid in ids:
        if company_id is not None and cid != company_id:
            continue
        async with CeleryAsyncSessionLocal() as db:
            sources = await configured(db, cid)
            now = datetime.now(timezone.utc)
            if not await reconcile(db, cid, sources, now):
                continue
            await _dispatch_processing(db, cid)
            for source in sources:
                if source_keys and source.key not in source_keys:
                    continue
                if source.source_type == "gdelt" or not source.supports_date_windows:
                    continue
                async with redis.from_url(settings.redis_url) as limiter:
                    if await limiter.exists(
                        f"nova:archive:pause:{source.source_type}",
                        f"nova:ingestion:lock:{cid}:{source.key}",
                    ):
                        continue
                row = await claim(db, cid, source, now, days=days)
                if row:
                    celery_app.send_task(
                        "ingestion.process_window",
                        args=[cid, source.key, row["day"].isoformat(), row["token"]],
                        queue=settings.recovery_queue_name,
                        expires=870,
                    )
                    queued.append((cid, source.key))
    return {"status": "queued" if queued else "idle", "queued_sources": queued}


async def _run_catch_up_window(company_id, source_key, day, token):
    from datetime import date
    from app.ingestion.archive import ProviderFailure
    from app.services.ingestion_catchup_service import finish, fingerprint

    if len(token) != 32 or "-" in token:
        return {"status": "stale"}
    async with CeleryAsyncSessionLocal() as db:
        source = next((s for s in await configured(db, company_id) if s.key == source_key), None)
        params = dict(cid=company_id, key=source_key, day=date.fromisoformat(day), token=token)
        row = (
            (
                await db.execute(
                    text("""SELECT d.*,c.query_hash,c.calendar_zone FROM ingestion_days d
            JOIN ingestion_checkpoints c USING(company_id,source_key)
            WHERE company_id=:cid AND source_key=:key AND day=:day AND token=:token
            AND d.status='in_progress' AND d.retry_at>now()"""),
                    params,
                )
            )
            .mappings()
            .first()
        )
        await db.commit()
        if not source or not row or fingerprint(source, row.calendar_zone) != row.query_hash:
            return {"status": "stale"}
        async with redis.from_url(settings.redis_url) as client:
            lock = f"nova:ingestion:lock:{company_id}:{source.key}"
            limit = f"nova:archive:pause:{source.source_type}"
            if not await client.set(lock, token, nx=True, ex=900):
                await finish(
                    db, row, datetime.now(timezone.utc), failure=ProviderFailure("live_poll_active", 60)
                )
                return {"status": "busy"}
            try:
                now = datetime.now(timezone.utc)
                if not await client.set(limit, token, nx=True, ex=45):
                    outcome = await finish(
                        db, row, now, failure=ProviderFailure("provider_busy", await client.ttl(limit))
                    )
                elif source.source_type == "newsapi" and not await _budget(client, now):
                    outcome = await finish(db, row, now, failure=ProviderFailure("daily_budget", 86400))
                else:
                    outcome = await recover(db, company_id, source, row)
                    if outcome in ("retry_pending", "failed"):
                        wait = await db.scalar(
                            text("""SELECT extract(epoch from retry_at-now()) FROM ingestion_days
                            WHERE company_id=:cid AND source_key=:key AND day=:day"""),
                            params,
                        )
                        await client.set(limit, token, ex=max(60, int(wait or 0) + 1))
                    await _dispatch_processing(db, company_id)
            finally:
                await _release_owned_lock(client, lock, token)
    await publish_live_event("backfill_progress", company_id, {"status": outcome})
    return {"status": outcome}


async def _budget(client, now):
    key = f"nova:archive:newsapi:{now.date()}"
    count = await client.incr(key)
    await client.expire(key, 172800)
    return count <= settings.recovery_newsapi_budget


async def _run_catch_up_check():
    return await _run_catch_up()


async def _run_historical_backfill(
    *,
    max_age_days: int = 3650,
    per_source_limit: int | None = 100,
) -> dict:
    async with CeleryAsyncSessionLocal() as db:
        profile = await get_active_company_profile(db)

        if profile is None:
            raise RuntimeError("No active company configured")

        if isinstance(db, AsyncSession):
            days = min(max_age_days, settings.backfill_max_days)
            return await _run_catch_up(days=days)

        # Preserve lightweight FakeSession test compatibility
        sources = await _get_ingestion_sources(db, profile.company_id)

        results = await run_sources(
            db=db,
            sources=sources,
            newsapi_api_key=settings.newsapi_api_key,
            newsapi_base_url=settings.newsapi_base_url,
            per_source_limit=per_source_limit,
            max_age_days=max_age_days,
        )

    inserted_article_ids = [
        article_id for result in results for article_id in result.inserted_article_ids
    ]

    for article_id in inserted_article_ids:
        celery_app.send_task(
            "processing.process_article",
            args=[
                article_id,
                profile.company_id,
            ],
        )

    return {
        "sources": [
            {
                "source_key": result.source_key,
                "source_name": result.source_name,
                "collected": result.collected,
                "inserted": result.inserted,
                "skipped": result.skipped,
                "inserted_article_ids": result.inserted_article_ids,
                "error": result.error,
            }
            for result in results
        ],
        "total_collected": sum(result.collected for result in results),
        "total_inserted": sum(result.inserted for result in results),
        "total_skipped": sum(result.skipped for result in results),
        "inserted_article_ids": inserted_article_ids,
        "processing_tasks_queued": len(inserted_article_ids),
        "failures": sum(1 for result in results if result.error is not None),
    }


@celery_app.task(
    bind=True,
    name="ingestion.live_poll",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
)
def live_ingestion_task(self, company_id=None) -> dict:
    if company_id is not None:
        return asyncio.run(_run_live_ingestion(company_id))
    ids = asyncio.run(_companies())
    for cid in ids:
        celery_app.send_task(
            "ingestion.live_poll", args=[cid], expires=settings.live_ingestion_interval_seconds
        )
    return {"companies": len(ids)}


@celery_app.task(
    bind=True,
    name="ingestion.catch_up",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
)
def catch_up_task(
    self,
    days: int | None = None,
    source_keys: list[str] | None = None,
    company_id: int | None = None,
) -> dict:
    return asyncio.run(_run_catch_up(days=days, source_keys=source_keys, company_id=company_id))


@celery_app.task(
    bind=True,
    name="ingestion.process_window",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=120,
    retry_jitter=True,
    max_retries=4,
)
def process_window_task(
    self,
    company_id: int,
    source_key: str,
    since_iso: str,
    until_iso: str,
) -> dict:
    return asyncio.run(_run_catch_up_window(company_id, source_key, since_iso, until_iso))


@celery_app.task(name="ingestion.catch_up_check")
def catch_up_check_task() -> dict:
    return asyncio.run(_run_catch_up_check())


@celery_app.task(
    bind=True,
    name="ingestion.historical_backfill",
    autoretry_for=(Exception,),
    retry_backoff=True,
    retry_backoff_max=60,
    retry_jitter=True,
    max_retries=3,
)
def historical_backfill_task(
    self,
    max_age_days: int = 3650,
    per_source_limit: int | None = 100,
) -> dict:
    return asyncio.run(
        _run_historical_backfill(
            max_age_days=max_age_days,
            per_source_limit=per_source_limit,
        )
    )


@worker_ready.connect
def _trigger_startup_catchup(**kwargs) -> None:
    try:
        celery_app.send_task("ingestion.catch_up")
        # A dedicated archive worker must never initiate report delivery.
        sender = kwargs.get("sender")
        queues = getattr(getattr(sender, "task_consumer", None), "queues", None)
        if settings.app_env != "test" and (
            queues is None or any(q.name == settings.celery_task_default_queue for q in queues)
        ):
            celery_app.send_task("reports.catch_up_missed")
    except Exception:
        logger.warning("Could not enqueue startup catch-up tasks on worker_ready", exc_info=True)
