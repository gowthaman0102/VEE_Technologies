from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from app.core.config import settings
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.schemas.dashboard import (
    EscalationHistoryItem,
    DashboardCompaniesResponse,
    DashboardArticleResponse,
    DashboardIntelligenceResponse,
    DashboardOverviewResponse,
    DashboardRiskAnalyticsResponse,
    RiskDrilldownResponse,
    CompanyOverviewResponse,
)
from app.services.dashboard_service import (
    get_escalation_history,
    get_dashboard_companies,
    get_dashboard_articles,
    get_dashboard_intelligence,
    get_dashboard_overview,
    get_dashboard_risk_analytics,
    get_dashboard_risk_analytics_drilldown,
    get_company_overview,
)


router = APIRouter(
    prefix="/dashboard",
    tags=["dashboard"],
)


@router.get("/escalations", response_model=list[EscalationHistoryItem])
async def read_escalation_history(company_id: int | None = Query(default=None, ge=1), db: AsyncSession = Depends(get_db)):
    return await get_escalation_history(db, company_id=company_id)


@router.get(
    "/overview",
    response_model=DashboardOverviewResponse,
)
async def read_dashboard_overview(
    company_id: int | None = Query(default=None, ge=1),
    db: AsyncSession = Depends(get_db),
):
    return await get_dashboard_overview(db, company_id=company_id)


@router.get(
    "/intelligence",
    response_model=DashboardIntelligenceResponse,
)
async def read_dashboard_intelligence(
    limit: int = Query(default=20, ge=1, le=10000),
    company_id: int | None = Query(default=None, ge=1),
    risk_levels: list[Literal["critical", "high"]] | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    return await get_dashboard_intelligence(
        db,
        limit=limit,
        company_id=company_id,
        risk_levels=risk_levels,
    )


@router.get(
    "/articles",
    response_model=DashboardArticleResponse,
)
async def read_dashboard_articles(
    company_id: int | None = Query(default=None, ge=1),
    metric: Literal["total", "processed", "high-risk", "critical-risk"] = Query(...),
    db: AsyncSession = Depends(get_db),
):
    return await get_dashboard_articles(db, metric=metric, company_id=company_id)


@router.get(
    "/risk-analytics",
    response_model=DashboardRiskAnalyticsResponse,
)
async def read_dashboard_risk_analytics(
    company_id: int | None = Query(default=None, ge=1),
    db: AsyncSession = Depends(get_db),
):
    return await get_dashboard_risk_analytics(db, company_id=company_id)


@router.get(
    "/companies",
    response_model=DashboardCompaniesResponse,
)
async def read_dashboard_companies(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    result = await get_dashboard_companies(db, company_ids=getattr(request.state, "company_ids", None))
    if hasattr(request.state, "company_ids"):
        selected = getattr(request.state, "selected_company", None)
        result.items.sort(key=lambda item: (item.id != selected, item.id))
    return result


@router.get(
    "/companies/{company_id}/overview",
    response_model=CompanyOverviewResponse,
)
async def read_company_overview(
    company_id: int,
    db: AsyncSession = Depends(get_db),
):
    return await get_company_overview(db, company_id, strict_scope=settings.requires_identity)


@router.get(
    "/risk-analytics/drilldown",
    response_model=RiskDrilldownResponse,
)
async def read_dashboard_risk_analytics_drilldown(
    company_id: int | None = Query(default=None, ge=1),
    metric: str = Query(...),
    value: str | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
):
    return await get_dashboard_risk_analytics_drilldown(
        db,
        metric=metric,
        value=value,
        page=page,
        page_size=page_size,
        search=search,
        company_id=company_id,
    )
