from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.embeddings import EmbeddingProvider
from app.embeddings.factory import get_embedding_provider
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


@dataclass
class SemanticSearchResult:
    article_id: int
    title: str
    source_name: str
    url: str
    distance: float
    similarity: float
    published_at: datetime | None = None
    publisher_name: str = ""
    collected_at: datetime | None = None
    event_type: str | None = None
    sentiment: str | None = None
    risk_level: str | None = None
    risk_score: float | None = None
    business_impact: str | None = None
    event_cluster_id: int | None = None


def _validate_semantic_params(
    query: str,
    limit: int | None,
    minimum_similarity: float | None,
    filters: SearchFilters,
    company_id: int | None,
) -> str:
    normalized_query = query.strip()
    if not normalized_query:
        raise ValueError("Semantic search query cannot be empty.")
    if limit is not None and limit < 1:
        raise ValueError("Semantic search limit must be at least 1.")
    if minimum_similarity is not None and not (-1.0 <= minimum_similarity <= 1.0):
        raise ValueError("Minimum similarity must be between -1 and 1.")

    company_scoped_filter_requested = any(
        value is not None
        for value in (
            filters.sentiment,
            filters.risk_level,
            filters.business_impact,
            filters.event_type,
            filters.event_cluster_id,
        )
    )
    if company_scoped_filter_requested and company_id is None:
        raise ValueError(
            "company_id is required for company-scoped semantic search filters."
        )
    return normalized_query


def _apply_semantic_filters(
    statement,
    *,
    query_model: str,
    distance_expression,
    minimum_similarity: float | None,
    company_id: int | None,
    filters: SearchFilters,
):
    statement = statement.where(
        Article.embedding_status == "success",
        Article.embedding_model == query_model,
        Article.embedding.is_not(None),
    )

    if minimum_similarity is not None:
        statement = statement.where(distance_expression <= (1.0 - minimum_similarity))

    if company_id is not None:
        statement = statement.outerjoin(
            ArticleTriage,
            (ArticleTriage.article_id == Article.id)
            & (ArticleTriage.company_id == company_id),
        ).where(
            or_(
                Article.company_id == company_id,
                ArticleTriage.company_id == company_id,
            )
        )

    if filters.start is not None:
        statement = statement.where(Article.published_at >= filters.start)

    if filters.end is not None:
        statement = statement.where(Article.published_at <= filters.end)

    if filters.source_name is not None:
        statement = statement.where(
            func.lower(Article.source_name) == filters.source_name.lower()
        )

    if filters.publisher_country_code is not None:
        if filters.publisher_country_code.lower() == "unknown":
            statement = statement.where(Article.publisher_country_method == "unknown")
        else:
            statement = statement.where(
                Article.publisher_country_code
                == filters.publisher_country_code.upper()
            )

    if filters.event_type is not None:
        statement = statement.where(
            func.lower(ArticleTriage.event_type) == filters.event_type.lower()
        )

    if filters.sentiment is not None:
        statement = statement.join(
            ArticleSentiment,
            (ArticleSentiment.article_id == Article.id)
            & (ArticleSentiment.company_id == company_id),
        ).where(
            func.lower(ArticleSentiment.label) == filters.sentiment.lower()
        )

    if filters.risk_level is not None:
        statement = statement.join(
            RiskAssessment,
            (RiskAssessment.article_id == Article.id)
            & (RiskAssessment.company_id == company_id),
        ).where(
            func.lower(RiskAssessment.risk_level) == filters.risk_level.lower()
        )

    if filters.business_impact is not None:
        statement = statement.join(
            ArticleBusinessImpact,
            (ArticleBusinessImpact.article_id == Article.id)
            & (ArticleBusinessImpact.company_id == company_id),
        ).where(
            func.lower(ArticleBusinessImpact.primary_category)
            == filters.business_impact.lower()
        )

    if filters.event_cluster_id is not None:
        statement = statement.join(
            EventClusterMembership,
            (EventClusterMembership.article_id == Article.id)
            & (EventClusterMembership.company_id == company_id),
        ).where(
            EventClusterMembership.cluster_id == filters.event_cluster_id
        )

    return statement


async def count_semantic_matches(
    db: AsyncSession,
    query: str,
    *,
    minimum_similarity: float | None = None,
    company_id: int | None = None,
    provider: EmbeddingProvider | None = None,
    filters: SearchFilters | None = None,
) -> int:
    filters = filters or SearchFilters()
    normalized_query = _validate_semantic_params(
        query, None, minimum_similarity, filters, company_id
    )
    embedding_provider = provider if provider is not None else get_embedding_provider()
    query_embedding = await embedding_provider.embed_text(normalized_query)
    distance_expression = Article.embedding.cosine_distance(query_embedding.vector)

    statement = _apply_semantic_filters(
        select(func.count(func.distinct(Article.id))).select_from(Article),
        query_model=query_embedding.model,
        distance_expression=distance_expression,
        minimum_similarity=minimum_similarity,
        company_id=company_id,
        filters=filters,
    )
    return int((await db.scalar(statement)) or 0)


async def _configure_hnsw_scan(db: AsyncSession, min_candidates: int) -> None:
    """Prevent pgvector HNSW default ef_search=40 from truncating paginated results."""
    if not isinstance(db, AsyncSession) or db.get_bind().dialect.name != "postgresql":
        return
    ef_search = max(200, min(1000, int(min_candidates)))
    try:
        async with db.begin_nested():
            await db.execute(text("SELECT '[0]'::vector"))
            await db.execute(text(f"SET LOCAL hnsw.ef_search = {ef_search}"))
    except Exception:
        return
    try:
        async with db.begin_nested():
            await db.execute(text("SET LOCAL hnsw.iterative_scan = 'strict_order'"))
    except Exception:
        return


async def semantic_search(
    db: AsyncSession,
    query: str,
    *,
    limit: int | None = 10,
    offset: int = 0,
    minimum_similarity: float | None = None,
    company_id: int | None = None,
    provider: EmbeddingProvider | None = None,
    filters: SearchFilters | None = None,
) -> list[SemanticSearchResult]:
    filters = filters or SearchFilters()
    normalized_query = _validate_semantic_params(
        query, limit, minimum_similarity, filters, company_id
    )

    await _configure_hnsw_scan(db, offset + (limit or 100))

    embedding_provider = (
        provider if provider is not None else get_embedding_provider()
    )
    query_embedding = await embedding_provider.embed_text(normalized_query)
    distance_expression = Article.embedding.cosine_distance(query_embedding.vector)

    statement = _apply_semantic_filters(
        select(
            Article.id,
            Article.title,
            Article.source_name,
            Article.url,
            Article.published_at,
            Article.collected_at,
            distance_expression.label("distance"),
        ),
        query_model=query_embedding.model,
        distance_expression=distance_expression,
        minimum_similarity=minimum_similarity,
        company_id=company_id,
        filters=filters,
    )

    statement = statement.order_by(distance_expression.asc())
    if offset > 0:
        statement = statement.offset(offset)
    if limit is not None:
        statement = statement.limit(limit)

    result = await db.execute(statement)

    search_results: list[SemanticSearchResult] = []
    for row in result.all():
        distance = float(row.distance)
        similarity = 1.0 - distance

        if minimum_similarity is not None and similarity < minimum_similarity:
            continue

        search_results.append(
            SemanticSearchResult(
                article_id=row.id,
                title=row.title,
                publisher_name=publisher_name(
                    row.source_name,
                    row.title,
                    row.url,
                ),
                source_name=row.source_name,
                url=row.url,
                published_at=row.published_at,
                collected_at=row.collected_at,
                distance=distance,
                similarity=similarity,
            )
        )

    if company_id is None or not search_results:
        return search_results

    enrichments = await get_search_result_enrichments(
        db,
        article_ids=[item.article_id for item in search_results],
        company_id=company_id,
    )

    return [
        SemanticSearchResult(
            article_id=item.article_id,
            title=item.title,
            publisher_name=item.publisher_name,
            source_name=item.source_name,
            url=item.url,
            published_at=item.published_at,
            collected_at=item.collected_at,
            distance=item.distance,
            similarity=item.similarity,
            event_type=(
                enrichments[item.article_id].event_type
                if item.article_id in enrichments
                else None
            ),
            sentiment=(
                enrichments[item.article_id].sentiment
                if item.article_id in enrichments
                else None
            ),
            risk_level=(
                enrichments[item.article_id].risk_level
                if item.article_id in enrichments
                else None
            ),
            risk_score=(
                enrichments[item.article_id].risk_score
                if item.article_id in enrichments
                else None
            ),
            business_impact=(
                enrichments[item.article_id].business_impact
                if item.article_id in enrichments
                else None
            ),
            event_cluster_id=(
                enrichments[item.article_id].event_cluster_id
                if item.article_id in enrichments
                else None
            ),
        )
        for item in search_results
    ]
