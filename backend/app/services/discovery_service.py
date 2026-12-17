from dataclasses import dataclass
from datetime import datetime
import re

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.article import Article
from app.models.article_business_impact import ArticleBusinessImpact
from app.models.article_sentiment import ArticleSentiment
from app.models.article_triage import ArticleTriage
from app.models.event_cluster import EventClusterMembership
from app.models.risk_assessment import RiskAssessment
from app.schemas.search_filters import SearchFilters
from app.services.search_enrichment_service import (
    get_search_result_enrichments,
)
from app.utils.article_metadata import publisher_name


@dataclass(frozen=True)
class KeywordSearchItem:
    article_id: int
    title: str
    source_name: str
    url: str
    published_at: datetime | None = None
    publisher_name: str = ""
    collected_at: datetime | None = None
    event_type: str | None = None
    sentiment: str | None = None
    risk_level: str | None = None
    risk_score: float | None = None
    business_impact: str | None = None
    event_cluster_id: int | None = None


def _build_keyword_match_clause(normalized: str):
    """Match quoted phrases literally or require all whitespace-separated terms."""
    if len(normalized) >= 2 and normalized.startswith('"') and normalized.endswith('"'):
        phrase = normalized[1:-1].strip()
        if phrase:
            pattern = f"%{phrase}%"
            return or_(
                Article.title.ilike(pattern),
                Article.description.ilike(pattern),
                Article.cleaned_content.ilike(pattern),
            )

    terms = [term for term in re.split(r"\s+", normalized) if term]
    if len(terms) <= 1:
        pattern = f"%{normalized}%"
        return or_(
            Article.title.ilike(pattern),
            Article.description.ilike(pattern),
            Article.cleaned_content.ilike(pattern),
        )

    return and_(
        *[
            or_(
                Article.title.ilike(f"%{term}%"),
                Article.description.ilike(f"%{term}%"),
                Article.cleaned_content.ilike(f"%{term}%"),
            )
            for term in terms
        ]
    )


def _apply_keyword_filters(
    stmt,
    *,
    query: str,
    company_id: int,
    filters: SearchFilters,
):
    normalized = query.strip()
    stmt = (
        stmt.outerjoin(
            ArticleTriage,
            (ArticleTriage.article_id == Article.id)
            & (ArticleTriage.company_id == company_id),
        )
        .where(
            or_(
                Article.company_id == company_id,
                ArticleTriage.company_id == company_id,
            ),
            _build_keyword_match_clause(normalized),
        )
    )

    if filters.start is not None:
        stmt = stmt.where(Article.published_at >= filters.start)

    if filters.end is not None:
        stmt = stmt.where(Article.published_at <= filters.end)

    if filters.source_name is not None:
        stmt = stmt.where(
            func.lower(Article.source_name) == filters.source_name.lower()
        )

    if filters.publisher_country_code is not None:
        if filters.publisher_country_code.lower() == "unknown":
            stmt = stmt.where(Article.publisher_country_method == "unknown")
        else:
            stmt = stmt.where(
                Article.publisher_country_code
                == filters.publisher_country_code.upper()
            )

    if filters.event_type is not None:
        stmt = stmt.where(
            func.lower(ArticleTriage.event_type) == filters.event_type.lower()
        )

    if filters.sentiment is not None:
        stmt = stmt.join(
            ArticleSentiment,
            (ArticleSentiment.article_id == Article.id)
            & (ArticleSentiment.company_id == company_id),
        ).where(
            func.lower(ArticleSentiment.label) == filters.sentiment.lower()
        )

    if filters.risk_level is not None:
        stmt = stmt.join(
            RiskAssessment,
            (RiskAssessment.article_id == Article.id)
            & (RiskAssessment.company_id == company_id),
        ).where(
            func.lower(RiskAssessment.risk_level) == filters.risk_level.lower()
        )

    if filters.business_impact is not None:
        stmt = stmt.join(
            ArticleBusinessImpact,
            (ArticleBusinessImpact.article_id == Article.id)
            & (ArticleBusinessImpact.company_id == company_id),
        ).where(
            func.lower(ArticleBusinessImpact.primary_category)
            == filters.business_impact.lower()
        )

    if filters.event_cluster_id is not None:
        stmt = stmt.join(
            EventClusterMembership,
            (EventClusterMembership.article_id == Article.id)
            & (EventClusterMembership.company_id == company_id),
        ).where(
            EventClusterMembership.cluster_id == filters.event_cluster_id
        )

    return stmt


async def count_keyword_matches(
    db: AsyncSession,
    *,
    query: str,
    company_id: int,
    filters: SearchFilters | None = None,
) -> int:
    normalized = query.strip()
    if not normalized:
        raise ValueError("query must not be empty")

    stmt = _apply_keyword_filters(
        select(func.count(func.distinct(Article.id))).select_from(Article),
        query=normalized,
        company_id=company_id,
        filters=filters or SearchFilters(),
    )
    return int((await db.scalar(stmt)) or 0)


async def keyword_search(
    db: AsyncSession,
    *,
    query: str,
    company_id: int,
    limit: int | None = 50,
    offset: int = 0,
    filters: SearchFilters | None = None,
) -> list[KeywordSearchItem]:
    normalized = query.strip()

    if not normalized:
        raise ValueError("query must not be empty")

    filters = filters or SearchFilters()
    stmt = _apply_keyword_filters(
        select(Article),
        query=normalized,
        company_id=company_id,
        filters=filters,
    )

    stmt = stmt.order_by(
        Article.published_at.desc().nullslast(),
        Article.id.desc(),
    )
    if offset > 0:
        stmt = stmt.offset(offset)
    if limit is not None:
        stmt = stmt.limit(limit)

    articles = list((await db.execute(stmt)).scalars().all())

    enrichments = await get_search_result_enrichments(
        db,
        article_ids=[article.id for article in articles],
        company_id=company_id,
    )

    return [
        KeywordSearchItem(
            article_id=article.id,
            title=article.title,
            publisher_name=publisher_name(
                article.source_name,
                article.title,
                article.url,
            ),
            source_name=article.source_name,
            url=article.url,
            published_at=article.published_at,
            collected_at=article.collected_at,
            event_type=(
                enrichments[article.id].event_type
                if article.id in enrichments
                else None
            ),
            sentiment=(
                enrichments[article.id].sentiment
                if article.id in enrichments
                else None
            ),
            risk_level=(
                enrichments[article.id].risk_level
                if article.id in enrichments
                else None
            ),
            risk_score=(
                enrichments[article.id].risk_score
                if article.id in enrichments
                else None
            ),
            business_impact=(
                enrichments[article.id].business_impact
                if article.id in enrichments
                else None
            ),
            event_cluster_id=(
                enrichments[article.id].event_cluster_id
                if article.id in enrichments
                else None
            ),
        )
        for article in articles
    ]
