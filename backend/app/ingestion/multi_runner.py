import logging
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.collectors.base import SourceWarningError
from app.ingestion.runner import IngestionResult, run_collector
from app.ingestion.sources import (
    NewsSource,
    build_collector,
)

logger = logging.getLogger(__name__)


@dataclass
class SourceIngestionResult:
    source_key: str
    source_name: str
    collected: int
    inserted: int
    skipped: int
    inserted_article_ids: list[int] = field(
        default_factory=list
    )
    error: str | None = None
    warning: str | None = None
    undated: int = 0
    rejected: int = 0


async def run_sources(
    db: AsyncSession,
    sources: list[NewsSource],
    *,
    newsapi_api_key: str | None = None,
    newsapi_base_url: str = "https://newsapi.org/v2",
    per_source_limit: int | None = None,
    max_age_days: int = 30,
    since: datetime | None = None,
    until: datetime | None = None,
    require_published_at: bool = False,
    company_id: int | None = None,
    gdelt_min_interval_seconds: float = 5.5,
) -> list[SourceIngestionResult]:
    results: list[SourceIngestionResult] = []

    for source in sources:
        try:
            try:
                collector = build_collector(
                    source,
                    newsapi_api_key=newsapi_api_key,
                    newsapi_base_url=newsapi_base_url,
                    gdelt_min_interval_seconds=gdelt_min_interval_seconds,
                )
            except TypeError:
                collector = build_collector(
                    source,
                    newsapi_api_key=newsapi_api_key,
                    newsapi_base_url=newsapi_base_url,
                )

            supports_windows = getattr(source, "supports_date_windows", True)
            effective_since = since if supports_windows else None
            effective_until = until if supports_windows else None

            kwargs: dict = {
                "db": db,
                "collector": collector,
                "limit": per_source_limit,
                "max_age_days": max_age_days,
            }
            if effective_since is not None or effective_until is not None:
                kwargs["since"] = effective_since
                kwargs["until"] = effective_until
            if company_id is not None:
                kwargs["company_id"] = company_id
            if require_published_at:
                kwargs["require_published_at"] = True

            result: IngestionResult = await run_collector(**kwargs)

            results.append(
                SourceIngestionResult(
                    source_key=source.key,
                    source_name=source.name,
                    collected=result.collected,
                    inserted=result.inserted,
                    skipped=result.skipped,
                    inserted_article_ids=(
                        result.inserted_article_ids
                    ),
                    undated=getattr(result, "undated", 0),
                    rejected=getattr(result, "rejected", 0),
                )
            )

        except SourceWarningError as exc:
            logger.warning(
                "Source warning for '%s': %s",
                source.key,
                exc,
            )
            results.append(
                SourceIngestionResult(
                    source_key=source.key,
                    source_name=source.name,
                    collected=0,
                    inserted=0,
                    skipped=0,
                    warning=str(exc),
                )
            )

        except Exception as exc:
            results.append(
                SourceIngestionResult(
                    source_key=source.key,
                    source_name=source.name,
                    collected=0,
                    inserted=0,
                    skipped=0,
                    error=str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__,
                )
            )

    return results
