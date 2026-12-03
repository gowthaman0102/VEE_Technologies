from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import settings
from app.ingestion.filters import ensure_utc
from app.models.alert import Alert
from app.models.article import Article
from app.models.risk_assessment import RiskAssessment
from app.models.risk_insight import RiskInsight
from app.services.alert_persistence_service import (
    save_alert,
)
from app.services.alert_rule_service import (
    decide_alert,
)
from app.services.alert_sla_service import (
    calculate_alert_sla,
)


class RiskAssessmentNotFoundError(
    ValueError
):
    pass


class RiskInsightNotFoundError(
    ValueError
):
    pass


@dataclass(frozen=True)
class AlertServiceResult:
    should_create_alert: bool
    alert: Alert | None


async def create_alert_for_intelligence(
    db,
    *,
    article_id: int,
    company_id: int,
    now: datetime | None = None,
) -> AlertServiceResult:
    risk_result = await db.execute(
        select(RiskAssessment).where(
            RiskAssessment.article_id
            == article_id,
            RiskAssessment.company_id
            == company_id,
        )
    )

    risk_record = (
        risk_result.scalar_one_or_none()
    )

    if risk_record is None:
        raise RiskAssessmentNotFoundError(
            "Risk assessment not found for "
            f"article {article_id} and "
            f"company {company_id}."
        )

    decision = decide_alert(
        escalation_action=(
            risk_record.escalation_action
        ),
    )

    if not decision.should_create_alert:
        return AlertServiceResult(
            should_create_alert=False,
            alert=None,
        )

    insight_result = await db.execute(
        select(RiskInsight).where(
            RiskInsight.article_id
            == article_id,
            RiskInsight.company_id
            == company_id,
        )
    )

    insight_record = (
        insight_result.scalar_one_or_none()
    )

    if insight_record is None:
        raise RiskInsightNotFoundError(
            "Risk insight not found for "
            f"article {article_id} and "
            f"company {company_id}."
        )

    current_time = ensure_utc(now if now is not None else datetime.now(timezone.utc))
    article = await db.get(Article, article_id) if hasattr(db, "get") else None
    is_backfill_suppressed = False
    if isinstance(article, Article):
        article_ts = article.published_at or article.collected_at
        if article_ts is not None:
            age = current_time - ensure_utc(article_ts)
            if age > timedelta(hours=settings.alert_max_age_hours):
                is_backfill_suppressed = True

    sla = calculate_alert_sla(
        alert_type=decision.alert_type,
        created_at=current_time,
    )

    message = (
        f"{insight_record.executive_summary}\n\n"
        "Recommended action: "
        f"{insight_record.recommended_action}"
    )

    if is_backfill_suppressed:
        alert = await save_alert(
            db,
            article_id=article_id,
            company_id=company_id,
            alert_type=decision.alert_type,
            severity=decision.severity,
            title=insight_record.headline,
            message=message,
            requires_immediate_delivery=False,
            sla_due_at=None,
            delivery_status="suppressed",
            delivery_channel="backfill",
            last_error=(
                f"Suppressed backfill alert: article older than "
                f"{settings.alert_max_age_hours}h."
            ),
        )
    else:
        alert = await save_alert(
            db,
            article_id=article_id,
            company_id=company_id,
            alert_type=decision.alert_type,
            severity=decision.severity,
            title=insight_record.headline,
            message=message,
            requires_immediate_delivery=(
                decision.requires_immediate_delivery
            ),
            sla_due_at=sla.due_at,
        )

    return AlertServiceResult(
        should_create_alert=True,
        alert=alert,
    )
