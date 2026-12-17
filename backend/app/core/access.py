"""Verify API access tokens and deny routes until their tenant scope is established."""
from functools import lru_cache
from urllib.parse import urlsplit

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from app.core.config import settings
from app.db.session import get_db
from app.models.report_schedule import ReportSchedule
from app.models.watchlist import WatchlistItem
from app.models.generated_report import GeneratedReport
from app.models.monitoring_topic import MonitoringTopic


@lru_cache(maxsize=4)
def key_client(url: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(url, timeout=4)


def verify_access_token(token: str) -> dict:
    # Key discovery is pinned to operator configuration, independent of token headers.
    if not settings.oidc_audience or any(
        urlsplit(value).scheme != "https" or not urlsplit(value).hostname
        for value in (settings.oidc_issuer, settings.oidc_jwks_url)
    ):
        raise HTTPException(503, "Identity provider is unavailable.")
    try:
        key = key_client(settings.oidc_jwks_url).get_signing_key_from_jwt(token)
        return jwt.decode(token, key.key, algorithms=["RS256"], issuer=settings.oidc_issuer,
                          audience=settings.oidc_audience, options={"require": ["sub", "exp", "iat"]})
    except jwt.PyJWKClientConnectionError as exc:
        raise HTTPException(503, "Identity provider is unavailable.") from exc
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "Invalid access token.", headers={"WWW-Authenticate": "Bearer"}) from exc


def require_company(claims: dict, company_id: int, write: bool) -> None:
    companies = claims.get(settings.oidc_companies_claim)
    roles = claims.get(settings.oidc_roles_claim)
    accepted = {"admin", "editor"} if write else {"admin", "editor", "viewer"}
    if (not isinstance(companies, list) or not isinstance(roles, list)
        or not any(type(value) in (str, int) and str(value) == str(company_id) for value in companies)
        or not any(isinstance(role, str) and role in accepted for role in roles)):
        raise HTTPException(403, "Access denied.")


async def authorize(request: Request, db: AsyncSession = Depends(get_db)) -> None:
    if not settings.requires_identity:
        return
    endpoint = request.scope["endpoint"]
    operation = (endpoint.__module__, endpoint.__name__)
    if operation in {("app.api.v1.health", "health_check"), ("app.api.v1.health", "readiness_check")}:
        return
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 16384:
        raise HTTPException(401, "Authentication required.", headers={"WWW-Authenticate": "Bearer"})
    claims = await run_in_threadpool(verify_access_token, token)
    request.state.actor = claims.get("sub")
    if operation in {
        ("app.api.v1.dashboard", "read_dashboard_companies"),
        ("app.api.v1.companies", "list_companies_endpoint"),
        ("app.api.v1.companies", "get_active_company_endpoint"),
    }:
        raw = claims.get(settings.oidc_companies_claim)
        if not isinstance(raw, list):
            raise HTTPException(403, "Access denied.")
        ids = sorted({int(v) for v in raw if type(v) in (str, int) and str(v).isascii()
                      and str(v).isdecimal() and len(str(v)) <= 18 and str(int(v)) == str(v)})
        if not ids:
            raise HTTPException(403, "Access denied.")
        require_company(claims, ids[0], False)
        selected = request.headers.get("x-nova-company")
        if selected is not None:
            if not selected.isascii() or not selected.isdecimal() or len(selected) > 18:
                raise HTTPException(403, "Access denied.")
            require_company(claims, int(selected), False)
            request.state.selected_company = int(selected)
        request.state.company_ids = ids
        return
    if operation in {
        ("app.api.v1.report_schedules", "read_report_schedules"),
        ("app.api.v1.report_schedules", "read_report_recipients"),
        ("app.api.v1.report_schedules", "create_report_schedule"),
        ("app.api.v1.report_schedules", "replace_report_recipients"),
        ("app.api.v1.dashboard", "read_company_overview"),
        ("app.api.v1.companies", "get_company_endpoint"),
        ("app.api.v1.companies", "get_company_configuration_endpoint"),
        ("app.api.v1.companies", "update_company_configuration_endpoint"),
        ("app.api.v1.companies", "get_company_context_endpoint"),
    }:
        value = request.path_params["company_id"]
        if not str(value).isascii() or not str(value).isdecimal() or len(str(value)) > 18:
            raise HTTPException(422, "Invalid company identifier.")
        require_company(claims, int(value), request.method != "GET")
        return
    if operation in {
        ("app.api.v1.live", "get_live_status"),
        ("app.api.v1.ingestion", "get_ingestion_coverage"),
        ("app.api.v1.ingestion", "trigger_catch_up"),
        ("app.api.v1.articles", "get_article_by_id"),
        ("app.api.v1.analytics", "read_analytics_overview"),
        ("app.api.v1.analytics", "read_article_trend"),
        ("app.api.v1.analytics", "read_sentiment_trend"),
        ("app.api.v1.analytics", "read_risk_trend"),
        ("app.api.v1.analytics", "read_business_impact"),
        ("app.api.v1.analytics", "read_business_impact_articles"),
        ("app.api.v1.analytics", "read_event_analytics"),
        ("app.api.v1.analytics", "read_source_analytics"),
        ("app.api.v1.analytics", "read_competitor_analytics"),
        ("app.api.v1.dashboard", "read_dashboard_articles"),
        ("app.api.v1.dashboard", "read_dashboard_risk_analytics"),
        ("app.api.v1.dashboard", "read_dashboard_risk_analytics_drilldown"),
        ("app.api.v1.dashboard", "read_escalation_history"),
        ("app.api.v1.dashboard", "read_dashboard_overview"),
        ("app.api.v1.discovery", "search_keyword"),
        ("app.api.v1.semantic_search", "search_articles"),
        ("app.api.v1.dashboard", "read_dashboard_intelligence"),
        ("app.api.v1.watchlist", "read_watchlist"),
        ("app.api.v1.watchlist", "read_watchlist_matches"),
        ("app.api.v1.reports", "get_report_summary"),
        ("app.api.v1.reports", "report_history"),
        ("app.api.v1.article_settings", "list_article_categories"),
    }:
        values = request.query_params.getlist("company_id")
        if len(values) != 1 or not values[0].isascii() or not values[0].isdecimal() or len(values[0]) > 18:
            raise HTTPException(403, "Select an authorized company.")
        require_company(claims, int(values[0]), request.method != "GET")
        return
    if operation in {("app.api.v1.reports", "generate_report"),
                     ("app.api.v1.reports", "export_report"),
                     ("app.api.v1.reports", "delete_reports_bulk"),
                     ("app.api.v1.article_settings", "create_article_category"),
                     ("app.api.v1.watchlist", "create_watchlist_entry")}:
        payload = await request.json()
        company_id = payload.get("company_id") if isinstance(payload, dict) else None
        if type(company_id) is not int:
            raise HTTPException(422, "Invalid company identifier.")
        require_company(claims, company_id, True)
        return
    if operation in {
        ("app.api.v1.report_schedules", "replace_report_schedule"),
        ("app.api.v1.report_schedules", "remove_report_schedule"),
        ("app.api.v1.watchlist", "update_watchlist_entry"),
        ("app.api.v1.watchlist", "delete_watchlist_entry"),
        ("app.api.v1.article_settings", "update_article_category"),
        ("app.api.v1.article_settings", "delete_article_category"),
    }:
        model, parameter = {
            "app.api.v1.watchlist": (WatchlistItem, "item_id"),
            "app.api.v1.article_settings": (MonitoringTopic, "category_id"),
            "app.api.v1.report_schedules": (ReportSchedule, "schedule_id"),
        }[operation[0]]
        value = str(request.path_params[parameter])
        if not value.isascii() or not value.isdecimal() or len(value) > 18:
            raise HTTPException(404, "Item not found.")
        owner = await db.scalar(select(model.company_id).where(model.id == int(value)))
        if owner is None:
            raise HTTPException(404, "Item not found.")
        try:
            require_company(claims, owner, True)
        except HTTPException as exc:
            raise HTTPException(404, "Item not found.") from exc
        return
    if operation in {
        ("app.api.v1.reports", "download_report"),
        ("app.api.v1.reports", "delete_report"),
    }:
        value = str(request.path_params["report_id"])
        if not value.isascii() or not value.isdecimal() or len(value) > 18:
            raise HTTPException(404, "Report not found.")
        company_id = await db.scalar(select(GeneratedReport.company_id).where(GeneratedReport.id == int(value)))
        if company_id is None:
            raise HTTPException(404, "Report not found.")
        try:
            require_company(claims, company_id, request.method == "DELETE")
        except HTTPException as exc:
            raise HTTPException(404, "Report not found.") from exc
        return
    raise HTTPException(403, "This operation is unavailable for this account.")
