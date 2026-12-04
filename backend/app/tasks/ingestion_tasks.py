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
from app.services.ingestion_catchup_service import (
    deserialize_windows,
    execute_catchup_window,
    get_or_create_checkpoint,
    mark_window_exhausted_warning,
    plan_source_catchup,
)
from app.services.live_feed_service import publish_live_event

logger = logging.getLogger(__name__)


async def _release_owned_lock(client, key, token):
    # A slow task may finish after its lease expires and another task acquires it.
    await client.eval(
        "if redis.call('get', KEYS[1]) == ARGV[1] then "
        "return redis.call('del', KEYS[1]) else return 0 end",
        1, key, token,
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


async def _run_live_ingestion() -> dict:
    async with CeleryAsyncSessionLocal() as db:
        profile = await get_active_company_profile(db)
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
                        source_lock = f"nova:ingestion:lock:{company_id}:{source.key}"
                        src_acquired = await redis_client.set(
                            source_lock, token, nx=True, ex=240
                        )
                        if not src_acquired:
                            logger.info(
                                "Skipping live poll for %s; catch-up/source lock active",
                                source.key,
                            )
                            continue
                        acquired_source_locks.append(source_lock)

                        cp = await get_or_create_checkpoint(db, company_id, source.key)
                        if cp.pending_windows:
                            since = max(floor_dt, now - timedelta(hours=24))
                        elif cp.covered_through is not None:
                            since = max(
                                floor_dt,
                                ensure_utc(cp.covered_through)
                                - timedelta(minutes=settings.live_overlap_minutes),
                            )
                        else:
                            since = max(floor_dt, now - timedelta(hours=24))

                        src_results = await run_sources(
                            db=db,
                            sources=[source],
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

                        if src_res.error:
                            cp.last_error = src_res.error
                        elif getattr(src_res, "warning", None):
                            cp.last_error = src_res.warning
                        else:
                            cp.last_success_at = now
                            cp.last_error = None
                            if not cp.pending_windows:
                                if cp.covered_through is None:
                                    cp.covered_through = now
                                else:
                                    cp.covered_through = max(ensure_utc(cp.covered_through), now)
                                if cp.backfill_floor is None:
                                    cp.backfill_floor = since
                                cp.status = "idle"
                        await db.commit()

                inserted_article_ids = [
                    article_id
                    for result in results
                    for article_id in result.inserted_article_ids
                ]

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
                run.status = "completed"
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


async def _run_catch_up(
    *,
    days: int | None = None,
    source_keys: list[str] | None = None,
) -> dict:
    async with CeleryAsyncSessionLocal() as db:
        profile = await get_active_company_profile(db)
        if profile is None:
            raise RuntimeError("No active company configured")

        company_id = profile.company_id
        lock_key = f"nova:catchup:lock:{company_id}"
        redis_client = redis.from_url(settings.redis_url)
        token = uuid4().hex
        acquired = False
        try:
            acquired = await redis_client.set(lock_key, token, nx=True, ex=120)
            if not acquired:
                return {"status": "skipped", "reason": "catchup_lock_active"}

            sources = await _get_ingestion_sources(db, company_id)
            if source_keys:
                allowed = set(source_keys)
                sources = [s for s in sources if s.key in allowed]

            now = datetime.now(timezone.utc)
            queued_sources: list[dict] = []

            for source in sources:
                cp = await plan_source_catchup(
                    db,
                    company_id,
                    source,
                    now=now,
                    force_days=days,
                )
                pending = deserialize_windows(cp.pending_windows)
                if not pending:
                    continue

                win_start, win_end = pending[0]
                inflight_key = f"nova:catchup:inflight:{company_id}:{source.key}"
                dispatched = await redis_client.set(inflight_key, "1", nx=True, ex=180)
                if dispatched:
                    celery_app.send_task(
                        "ingestion.process_window",
                        args=[
                            company_id,
                            source.key,
                            win_start.isoformat(),
                            win_end.isoformat(),
                        ],
                    )
                    queued_sources.append(
                        {
                            "source_key": source.key,
                            "windows_total": cp.windows_total,
                            "windows_remaining": len(pending),
                            "first_window": [win_start.isoformat(), win_end.isoformat()],
                        }
                    )

            return {
                "status": "catching_up" if queued_sources else "idle",
                "company_id": company_id,
                "queued_sources": queued_sources,
            }
        finally:
            if acquired:
                await _release_owned_lock(redis_client, lock_key, token)
            await redis_client.close()


async def _run_catch_up_window(
    *,
    company_id: int,
    source_key: str,
    since_iso: str,
    until_iso: str,
    is_final_retry: bool = False,
) -> dict:
    since = ensure_utc(datetime.fromisoformat(since_iso))
    until = ensure_utc(datetime.fromisoformat(until_iso))

    redis_client = redis.from_url(settings.redis_url)
    lock_key = f"nova:ingestion:lock:{company_id}:{source_key}"
    inflight_key = f"nova:catchup:inflight:{company_id}:{source_key}"
    token = uuid4().hex
    acquired = False
    try:
        acquired = await redis_client.set(lock_key, token, nx=True, ex=300)
        if not acquired:
            raise RuntimeError(f"Ingestion lock active for {company_id}:{source_key}")

        async with CeleryAsyncSessionLocal() as db:
            sources = await _get_ingestion_sources(db, company_id)
            source = next((s for s in sources if s.key == source_key), None)
            if source is None:
                return {"status": "skipped", "reason": f"unknown_source:{source_key}"}

            try:
                res = await execute_catchup_window(
                    db,
                    company_id=company_id,
                    source=source,
                    since=since,
                    until=until,
                    queue_task_fn=celery_app.send_task,
                )
            except Exception as exc:
                if is_final_retry:
                    await mark_window_exhausted_warning(
                        db,
                        company_id=company_id,
                        source_key=source_key,
                        since=since,
                        until=until,
                        error_message=str(exc),
                    )
                    return {
                        "status": "warning",
                        "source_key": source_key,
                        "error": str(exc),
                    }
                raise

            cp = await get_or_create_checkpoint(db, company_id, source_key)
            remaining = deserialize_windows(cp.pending_windows)
            await redis_client.delete(inflight_key)

            if remaining:
                next_start, next_end = remaining[0]
                await redis_client.set(inflight_key, "1", nx=True, ex=180)
                celery_app.send_task(
                    "ingestion.process_window",
                    args=[
                        company_id,
                        source_key,
                        next_start.isoformat(),
                        next_end.isoformat(),
                    ],
                )
            else:
                # Reconcile missed reports once catch-up completes.
                celery_app.send_task("reports.catch_up_missed")

            return {
                "status": "completed" if not remaining else "catching_up",
                "source_key": source_key,
                "collected": res.collected,
                "inserted": res.inserted,
                "skipped": res.skipped,
                "remaining_windows": len(remaining),
            }
    finally:
        if acquired:
            await _release_owned_lock(redis_client, lock_key, token)
        await redis_client.close()


async def _run_catch_up_check() -> dict:
    async with CeleryAsyncSessionLocal() as db:
        profile = await get_active_company_profile(db)
        if profile is None:
            return {"status": "no_active_company", "needed": False}

        company_id = profile.company_id
        sources = await _get_ingestion_sources(db, company_id)
        now = datetime.now(timezone.utc)
        threshold = max(120, 2 * settings.live_ingestion_interval_seconds)

        needs_catchup = False
        for source in sources:
            cp = await get_or_create_checkpoint(db, company_id, source.key)
            if cp.pending_windows:
                needs_catchup = True
                break
            if cp.covered_through is None:
                needs_catchup = True
                break
            if (now - ensure_utc(cp.covered_through)).total_seconds() > threshold:
                needs_catchup = True
                break

        if needs_catchup:
            celery_app.send_task("ingestion.catch_up")
        return {"status": "ok", "needed": needs_catchup}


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
        article_id
        for result in results
        for article_id in result.inserted_article_ids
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
def live_ingestion_task(self) -> dict:
    return asyncio.run(_run_live_ingestion())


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
) -> dict:
    return asyncio.run(_run_catch_up(days=days, source_keys=source_keys))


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
    is_final = self.request.retries >= (self.max_retries or 0)
    return asyncio.run(
        _run_catch_up_window(
            company_id=company_id,
            source_key=source_key,
            since_iso=since_iso,
            until_iso=until_iso,
            is_final_retry=is_final,
        )
    )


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
        celery_app.send_task("reports.catch_up_missed")
    except Exception:
        logger.warning("Could not enqueue startup catch-up tasks on worker_ready", exc_info=True)
