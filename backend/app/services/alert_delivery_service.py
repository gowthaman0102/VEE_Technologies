from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.core.config import settings
from app.ingestion.filters import ensure_utc
from app.models.alert import Alert
from app.models.article import Article
from app.services.slack_alert_service import (
    SlackDeliveryResult,
    send_alert_to_slack,
)


class AlertNotFoundError(ValueError):
    pass


async def deliver_alert(
    db,
    *,
    alert_id: int,
    now: datetime | None = None,
) -> Alert:
    result = await db.execute(
        select(Alert).where(
            Alert.id == alert_id,
        ).with_for_update()
    )

    alert = result.scalar_one_or_none()

    if alert is None:
        raise AlertNotFoundError(
            f"Alert {alert_id} not found."
        )

    if alert.delivery_status in {"delivered", "suppressed"}:
        return alert

    current_time = ensure_utc(now if now is not None else datetime.now(timezone.utc))
    article = await db.get(Article, alert.article_id) if hasattr(db, "get") else None
    if isinstance(article, Article):
        article_ts = article.published_at or article.collected_at
        if article_ts is not None and (current_time - ensure_utc(article_ts)) > timedelta(
            hours=settings.alert_max_age_hours
        ):
            alert.delivery_status = "suppressed"
            alert.delivery_channel = "backfill"
            alert.requires_immediate_delivery = False
            alert.sla_due_at = None
            alert.last_error = (
                f"Suppressed backfill alert: article older than "
                f"{settings.alert_max_age_hours}h."
            )
            await db.commit()
            await db.refresh(alert)
            return alert

    alert.delivery_channel = "slack"

    delivery: SlackDeliveryResult = (
        await send_alert_to_slack(
            alert=alert,
        )
    )

    if delivery.delivered:
        alert.delivery_status = "delivered"
        alert.delivered_at = datetime.now(
            timezone.utc
        )
        alert.last_error = None

    else:
        alert.delivery_status = "failed"
        alert.retry_count += 1
        alert.last_error = delivery.error

    await db.commit()
    await db.refresh(alert)

    return alert
