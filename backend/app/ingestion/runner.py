import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.ingestion.collectors.base import BaseCollector
from app.ingestion.types import CollectedArticle
from app.processing.normalization import canonicalize_url
from app.processing.url_resolver import is_google_news_url
from app.services.active_company_profile_service import (
    ActiveCompanyProfile,
    get_active_company_profile,
)
from app.services.article_service import save_collected_article
from app.services.pre_ingestion_validation_service import (
    PreIngestionValidationResult,
    validate_article_for_company,
)

logger = logging.getLogger(__name__)


ArticleValidator = Callable[
    [
        CollectedArticle,
        ActiveCompanyProfile,
    ],
    Awaitable[PreIngestionValidationResult],
]


@dataclass
class IngestionResult:
    collected: int
    inserted: int
    skipped: int
    inserted_article_ids: list[int] = field(default_factory=list)
    undated: int = 0
    rejected: int = 0


async def _collect_with_range(
    collector: BaseCollector,
    *,
    since: datetime | None,
    until: datetime | None,
) -> list[CollectedArticle]:
    if since is None and until is None:
        return await collector.collect()
    try:
        return await collector.collect(since=since, until=until)
    except TypeError:
        return await collector.collect()


async def run_collector(
    db: AsyncSession,
    collector: BaseCollector,
    limit: int | None = None,
    *,
    company_id: int | None = None,
    recovery_day=None,
    recovery_lease=None,
    validator: ArticleValidator | None = None,
    max_age_days: int = 30,
    since: datetime | None = None,
    until: datetime | None = None,
    require_published_at: bool = False,
) -> IngestionResult:
    articles = await _collect_with_range(
        collector,
        since=since,
        until=until,
    )

    if limit is not None:
        articles = articles[:limit]

    profile = (
        await get_active_company_profile(db, company_id)
        if company_id is not None
        else await get_active_company_profile(db)
    )
    if company_id is not None:
        await db.commit()

    if profile is None:
        raise RuntimeError("No active company configured")

    resolved_validator = validator if validator is not None else validate_article_for_company

    inserted = 0
    skipped = 0
    undated = 0
    rejected = 0
    inserted_article_ids: list[int] = []

    for article in articles:
        if recovery_day and (
            article.published_at_is_approximate
            or not article.published_at
            or not since <= article.published_at < until
        ):
            skipped += 1
            rejected += 1
            continue
        if recovery_day:
            from app.ingestion.archive import public_url

            if not await public_url(article.url):
                rejected += 1
                skipped += 1
                continue
        try:
            validation = await resolved_validator(
                article,
                profile,
                max_age_days=max_age_days,
                require_published_at=require_published_at,
                **({"metadata_only": True} if (recovery_day or (company_id is not None and is_google_news_url(article.url))) and validator is None else {}),
            )
        except TypeError:
            try:
                validation = await resolved_validator(
                    article,
                    profile,
                    max_age_days=max_age_days,
                )
            except TypeError:
                validation = await resolved_validator(
                    article,
                    profile,
                )

        if not validation.accepted:
            skipped += 1
            if validation.reason == "undated":
                undated += 1
            else:
                rejected += 1
            continue

        if (
            not article.canonical_url
            and validation.resolved_url
            and not is_google_news_url(validation.resolved_url)
        ):
            canonical = canonicalize_url(validation.resolved_url)
            if canonical:
                article.canonical_url = canonical

        saved_article, created = await save_collected_article(
            db,
            article,
            company_id=profile.company_id,
            **(
                {"recovery_day": recovery_day, "recovery_lease": recovery_lease} if recovery_day else {}
            ),
        )

        if created:
            inserted += 1
            inserted_article_ids.append(saved_article.id)
        else:
            skipped += 1

    logger.info(
        "Ingestion collector=%s window=%s..%s collected=%d inserted=%d skipped=%d undated=%d rejected=%d",
        getattr(collector, "source_name", type(collector).__name__),
        since.isoformat() if since else None,
        until.isoformat() if until else None,
        len(articles),
        inserted,
        skipped,
        undated,
        rejected,
    )

    return IngestionResult(
        collected=len(articles),
        inserted=inserted,
        skipped=skipped,
        inserted_article_ids=(inserted_article_ids),
        undated=undated,
        rejected=rejected,
    )
