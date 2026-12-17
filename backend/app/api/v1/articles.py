from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.article import Article
from app.models.article_business_impact import ArticleBusinessImpact
from app.models.article_competitor_mention import ArticleCompetitorMention
from app.models.article_triage import ArticleTriage
from app.models.article_sentiment import ArticleSentiment
from app.models.risk_assessment import RiskAssessment
from app.models.risk_insight import RiskInsight
from app.schemas.article import ArticleResponse
from app.services.active_company_profile_service import (
    get_active_company_profile,
)
from app.services.article_service import (
    get_article,
    list_articles,
)
from app.utils.article_metadata import publisher_name, resolve_publisher_url


router = APIRouter(
    prefix="/articles",
    tags=["Articles"],
)


@router.get(
    "",
    response_model=list[ArticleResponse],
)
async def get_articles(
    limit: int = Query(
        default=100,
        ge=1,
        le=500,
    ),
    db: AsyncSession = Depends(get_db),
) -> list[ArticleResponse]:
    articles = await list_articles(
        db,
        limit=limit,
    )

    return [
        ArticleResponse(
            **article.__dict__,
            publisher_name=publisher_name(
                article.source_name,
                article.title,
                article.url,
                article.canonical_url,
            ),
            publisher_url=resolve_publisher_url(
                article.url,
                article.canonical_url,
            ),
        )
        for article in articles
    ]


@router.get(
    "/{article_id}",
    response_model=ArticleResponse,
)
async def get_article_by_id(
    article_id: int,
    company_id: int | None = None,
    db: AsyncSession = Depends(get_db),
) -> ArticleResponse:
    scoped_request = company_id is not None
    if company_id is None:
        article = await get_article(db, article_id)
    else:
        visible = select(ArticleTriage.id).where(
            ArticleTriage.article_id == Article.id, ArticleTriage.company_id == company_id
        ).exists()
        article = await db.scalar(select(Article).where(
            Article.id == article_id, (Article.company_id == company_id) | visible
        ))

    if article is None:
        raise HTTPException(
            status_code=404,
            detail="Article not found",
        )

    # Fetch company-scoped intelligence enrichments when available
    enrichments: dict[str, object] = {}

    if company_id is None:
        profile = await get_active_company_profile(db)
        company_id = profile.company_id if profile else None

    if company_id is not None and isinstance(db, AsyncSession):
        enrichments = await _load_article_enrichments(db, article_id=article_id, company_id=company_id)

    values = dict(article.__dict__)
    if scoped_request:
        values.update(company_id=company_id, extraction_error=None)
    return ArticleResponse(
        **values,
        publisher_name=publisher_name(
            article.source_name,
            article.title,
            article.url,
            article.canonical_url,
        ),
        publisher_url=resolve_publisher_url(
            article.url,
            article.canonical_url,
        ),
        **enrichments,
    )


async def _load_article_enrichments(
    db: AsyncSession,
    *,
    article_id: int,
    company_id: int,
) -> dict[str, object]:
    sentiment_label = await db.scalar(
        select(ArticleSentiment.label).where(
            ArticleSentiment.article_id == article_id,
            ArticleSentiment.company_id == company_id,
        )
    )
    triage = await db.scalar(
        select(ArticleTriage).where(
            ArticleTriage.article_id == article_id,
            ArticleTriage.company_id == company_id,
        )
    )
    assessment = await db.scalar(
        select(RiskAssessment).where(
            RiskAssessment.article_id == article_id,
            RiskAssessment.company_id == company_id,
        )
    )
    insight = await db.scalar(
        select(RiskInsight).where(
            RiskInsight.article_id == article_id,
            RiskInsight.company_id == company_id,
        )
    )
    impact = await db.scalar(
        select(ArticleBusinessImpact.primary_category).where(
            ArticleBusinessImpact.article_id == article_id,
            ArticleBusinessImpact.company_id == company_id,
        )
    )
    competitor_row = await db.scalar(
        select(ArticleCompetitorMention.competitors).where(
            ArticleCompetitorMention.article_id == article_id,
            ArticleCompetitorMention.company_id == company_id,
        )
    )
    competitors = list(competitor_row) if isinstance(competitor_row, list) else []

    return {
        "sentiment": sentiment_label,
        "risk_level": assessment.risk_level if assessment else None,
        "risk_score": assessment.risk_score if assessment else None,
        "business_impact": impact,
        "event_type": triage.event_type if triage else None,
        "executive_summary": insight.executive_summary if insight else None,
        "summary": triage.summary if triage else None,
        "why_it_matters": triage.why_it_matters if triage else None,
        "recommended_action": insight.recommended_action if insight else None,
        "urgency": triage.urgency if triage else None,
        "escalation_action": assessment.escalation_action if assessment else None,
        "monitoring_topic": assessment.monitoring_topic if assessment else None,
        "confidence": triage.confidence if triage else None,
        "competitor_mentions": competitors,
    }
