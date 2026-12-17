from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.celery_app import celery_app
from app.db.session import get_db
from app.ingestion.multi_runner import run_sources
from app.ingestion.sources import (
    get_sources_for_config,
    resolve_runtime_sources,
)
from app.schemas.ingestion import (
    CatchUpRequest,
    CatchUpResponse,
    IngestionCoverageResponse,
    IngestionRunRequest,
    IngestionRunResponse,
    SourceIngestionResponse,
    SourceResponse,
)
from app.services.active_company_profile_service import get_active_company_profile
from app.services.client_configuration_service import get_client_config
from app.services.ingestion_catchup_service import get_coverage_report


router = APIRouter(
    prefix="/ingestion",
    tags=["Ingestion"],
)

_DEFAULT_GET_SOURCES_FOR_CONFIG = get_sources_for_config


def _resolve_api_sources(config) -> list:
    if get_sources_for_config is not _DEFAULT_GET_SOURCES_FOR_CONFIG:
        return get_sources_for_config(config)
    return resolve_runtime_sources(
        config,
        include_gdelt=settings.gdelt_enabled,
        include_newsapi=settings.newsapi_enabled,
        newsapi_api_key=settings.newsapi_api_key,
    )


def _queue_processing_tasks(
    results: list,
    company_id: int,
) -> None:
    for result in results:
        for article_id in result.inserted_article_ids:
            try:
                celery_app.send_task(
                    "processing.process_article",
                    args=[article_id, company_id],
                )
            except Exception:
                continue


def _build_run_response(results: list) -> IngestionRunResponse:
    response_results = [
        SourceIngestionResponse(
            source_key=result.source_key,
            source_name=result.source_name,
            collected=result.collected,
            inserted=result.inserted,
            skipped=result.skipped,
            error=result.error,
            warning=getattr(result, "warning", None),
        )
        for result in results
    ]

    return IngestionRunResponse(
        sources=response_results,
        total_collected=sum(result.collected for result in results),
        total_inserted=sum(result.inserted for result in results),
        total_skipped=sum(result.skipped for result in results),
        failures=sum(1 for result in results if result.error is not None),
    )


@router.get(
    "/sources",
    response_model=list[SourceResponse],
)
async def list_ingestion_sources(
    db: AsyncSession = Depends(get_db),
) -> list[SourceResponse]:
    profile = await get_active_company_profile(db)
    if profile is None:
        raise HTTPException(status_code=404, detail="No active company configured")
    config = await get_client_config(db, profile.company_id)
    sources = _resolve_api_sources(config)

    return [
        SourceResponse(
            key=source.key,
            name=source.name,
            source_type=source.source_type,
            language=source.language,
            enabled=source.enabled,
            category=source.category,
        )
        for source in sources
    ]


@router.post(
    "/run",
    response_model=IngestionRunResponse,
)
async def run_ingestion(
    request: IngestionRunRequest,
    db: AsyncSession = Depends(get_db),
) -> IngestionRunResponse:
    profile = await get_active_company_profile(db)
    if profile is None:
        raise HTTPException(status_code=404, detail="No active company configured")
    config = await get_client_config(db, profile.company_id)
    available_sources = _resolve_api_sources(config)
    sources_by_key = {source.key: source for source in available_sources}

    if request.source_keys:
        sources = []

        for key in request.source_keys:
            source = sources_by_key.get(key)

            if source is None:
                raise HTTPException(
                    status_code=404,
                    detail=f"Unknown source: {key}",
                )

            if not source.enabled:
                raise HTTPException(
                    status_code=400,
                    detail=f"Source is disabled: {key}",
                )

            sources.append(source)

    else:
        sources = available_sources

    results = await run_sources(
        db=db,
        sources=sources,
        newsapi_api_key=settings.newsapi_api_key,
        newsapi_base_url=settings.newsapi_base_url,
        per_source_limit=request.per_source_limit,
        max_age_days=(
            request.max_age_days
            if request.max_age_days is not None
            else settings.effective_live_max_age_days
        ),
        gdelt_min_interval_seconds=settings.gdelt_min_request_interval_seconds,
    )
    _queue_processing_tasks(results, profile.company_id)
    return _build_run_response(results)


@router.post(
    "/run/{source_key}",
    response_model=IngestionRunResponse,
)
async def run_single_source(
    source_key: str,
    request: IngestionRunRequest,
    db: AsyncSession = Depends(get_db),
) -> IngestionRunResponse:
    profile = await get_active_company_profile(db)
    if profile is None:
        raise HTTPException(status_code=404, detail="No active company configured")
    config = await get_client_config(db, profile.company_id)
    source = next(
        (item for item in _resolve_api_sources(config) if item.key == source_key),
        None,
    )

    if source is None:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown source: {source_key}",
        )

    if not source.enabled:
        raise HTTPException(
            status_code=400,
            detail=f"Source is disabled: {source_key}",
        )

    results = await run_sources(
        db=db,
        sources=[source],
        newsapi_api_key=settings.newsapi_api_key,
        newsapi_base_url=settings.newsapi_base_url,
        per_source_limit=request.per_source_limit,
        max_age_days=(
            request.max_age_days
            if request.max_age_days is not None
            else settings.effective_live_max_age_days
        ),
        gdelt_min_interval_seconds=settings.gdelt_min_request_interval_seconds,
    )
    _queue_processing_tasks(results, profile.company_id)
    return _build_run_response(results)


@router.post(
    "/catch-up",
    response_model=CatchUpResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def trigger_catch_up(
    request: CatchUpRequest | None = Body(default=None),
    company_id: int | None = None,
) -> CatchUpResponse:
    req = request or CatchUpRequest()
    if settings.requires_identity:
        from redis.asyncio import from_url
        from redis.exceptions import RedisError
        try:
            async with from_url(settings.redis_url, socket_timeout=3, socket_connect_timeout=3) as client:
                accepted=await client.set(f"nova:manual-recovery:{company_id}", "1", nx=True, ex=60)
        except RedisError as exc:
            raise HTTPException(503, "Recovery coordinator unavailable") from exc
        if not accepted:
            raise HTTPException(429, "Recovery already requested", headers={"Retry-After":"60"})
    try:
        task = celery_app.send_task(
            "ingestion.catch_up",
            kwargs={"days": req.days, "source_keys": req.source_keys, "company_id": company_id},
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Failed to enqueue catch-up task",
        ) from exc

    return CatchUpResponse(
        status="queued",
        task_id=getattr(task, "id", None),
        message="Ingestion catch-up enqueued.",
    )


@router.get(
    "/coverage",
    response_model=IngestionCoverageResponse,
)
async def get_ingestion_coverage(
    days: int = Query(default=90, ge=1, le=365),
    company_id: int | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
) -> IngestionCoverageResponse:
    target_company_id = company_id
    if target_company_id is None:
        profile = await get_active_company_profile(db)
        if profile is None:
            raise HTTPException(status_code=404, detail="No active company configured")
        target_company_id = profile.company_id

    report = await get_coverage_report(db, company_id=target_company_id, days=days)
    return IngestionCoverageResponse(**report)

