from datetime import datetime, timedelta, timezone

from app.ingestion.types import CollectedArticle


def ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def filter_recent_articles(
    articles: list[CollectedArticle],
    max_age_days: int,
    now: datetime | None = None,
    *,
    require_published_at: bool = False,
    max_future_skew_minutes: int = 5,
) -> list[CollectedArticle]:
    if max_age_days <= 0:
        raise ValueError(
            "max_age_days must be greater than zero"
        )

    current_time = ensure_utc(
        now if now is not None else datetime.now(timezone.utc)
    )
    cutoff = current_time - timedelta(days=max_age_days)
    future_limit = current_time + timedelta(minutes=max_future_skew_minutes)

    recent: list[CollectedArticle] = []

    for article in articles:
        published_at = article.published_at

        if published_at is None:
            if not require_published_at:
                recent.append(article)
            continue

        published_utc = ensure_utc(published_at)

        if published_utc > future_limit:
            continue

        if published_utc >= cutoff:
            recent.append(article)

    return recent
