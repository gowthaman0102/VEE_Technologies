import logging
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

import feedparser
import httpx

from app.ingestion.collectors.base import BaseCollector
from app.ingestion.filters import ensure_utc
from app.ingestion.types import CollectedArticle

logger = logging.getLogger(__name__)

GOOGLE_NEWS_EMPIRICAL_CAP = 100
GOOGLE_NEWS_DEFAULT_SPLIT_THRESHOLD = 90


def is_google_news_search_url(feed_url: str) -> bool:
    try:
        parsed = urlsplit(feed_url)
    except ValueError:
        return False
    return (
        "news.google.com" in (parsed.hostname or "").lower()
        and "/rss/search" in parsed.path.lower()
    )


def build_google_news_window_url(
    feed_url: str,
    *,
    since: datetime | None,
    until: datetime | None,
    query_override: str | None = None,
) -> str:
    parsed = urlsplit(feed_url)
    params = parse_qs(parsed.query, keep_blank_values=True)

    base_q = query_override or (params.get("q") or [""])[0]
    tokens = [base_q.strip()] if base_q.strip() else []

    if since is not None:
        since_utc = ensure_utc(since)
        # Google News after:/before: uses US Pacific midnight (UTC-8 / UTC-7),
        # so shift back 8h to avoid missing 00:00..08:00 UTC of the start day.
        after_date = (since_utc - timedelta(hours=8)).date()
        tokens.append(f"after:{after_date.isoformat()}")

    if until is not None:
        until_utc = ensure_utc(until)
        before_date = (until_utc + timedelta(hours=16)).date()
        if since is not None:
            since_date = (ensure_utc(since) - timedelta(hours=8)).date()
            if before_date <= since_date:
                before_date = since_date + timedelta(days=1)
        tokens.append(f"before:{before_date.isoformat()}")

    flat_params = {k: v[0] for k, v in params.items() if v}
    flat_params["q"] = " ".join(tokens)
    return urlunsplit(
        (
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            urlencode(flat_params),
            "",
        )
    )


class RSSCollector(BaseCollector):
    def __init__(
        self,
        feed_url: str,
        source_name: str,
        language: str | None = None,
        timeout: float = 15.0,
        query_variants: list[str] | None = None,
        split_threshold: int = GOOGLE_NEWS_DEFAULT_SPLIT_THRESHOLD,
    ) -> None:
        if not feed_url.strip():
            raise ValueError("RSS feed URL is required")

        if not source_name.strip():
            raise ValueError("RSS source name is required")

        if timeout <= 0:
            raise ValueError(
                "RSS timeout must be greater than zero"
            )

        self.feed_url = feed_url
        self.source_name = source_name
        self.language = language
        self.timeout = timeout
        self.query_variants = [v.strip() for v in (query_variants or []) if v and v.strip()]
        self.split_threshold = max(1, split_threshold)

    async def collect(
        self,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> list[CollectedArticle]:
        if since is None and until is None:
            return await self._fetch_feed(self.feed_url)

        since_utc = ensure_utc(since) if since is not None else None
        until_utc = ensure_utc(until) if until is not None else None

        if not is_google_news_search_url(self.feed_url):
            raw_articles = await self._fetch_feed(self.feed_url)
            return self._filter_by_window(
                raw_articles,
                since_utc=since_utc,
                until_utc=until_utc,
            )

        primary_url = build_google_news_window_url(
            self.feed_url,
            since=since_utc,
            until=until_utc,
        )
        entries = await self._fetch_feed(
            primary_url,
            headers={"User-Agent": "Mozilla/5.0"},
        )

        merged: dict[str, CollectedArticle] = {}
        for item in entries:
            key = item.external_id or item.url
            merged.setdefault(key, item)

        if len(entries) >= self.split_threshold and self.query_variants:
            logger.info(
                "Google News feed '%s' hit %d entries (threshold %d); splitting across %d query variants",
                self.source_name,
                len(entries),
                self.split_threshold,
                len(self.query_variants),
            )
            for variant in self.query_variants:
                variant_url = build_google_news_window_url(
                    self.feed_url,
                    since=since_utc,
                    until=until_utc,
                    query_override=variant,
                )
                variant_entries = await self._fetch_feed(
                    variant_url,
                    headers={"User-Agent": "Mozilla/5.0"},
                )
                for item in variant_entries:
                    key = item.external_id or item.url
                    merged.setdefault(key, item)

        return self._filter_by_window(
            list(merged.values()),
            since_utc=since_utc,
            until_utc=until_utc,
        )

    async def _fetch_feed(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
    ) -> list[CollectedArticle]:
        import asyncio
        async with asyncio.timeout(self.timeout), httpx.AsyncClient(
            timeout=self.timeout, trust_env=False,
        ) as client:
            # Configured live feeds must not redirect to arbitrary destinations.
            response = await client.get(url, headers=headers) if headers else await client.get(url)
            response.raise_for_status()
            body=response.content
            if len(body)>3_000_000:
                raise httpx.RequestError("Feed too large")

        feed = feedparser.parse(body)

        articles: list[CollectedArticle] = []

        for entry in feed.entries:
            title = entry.get(
                "title",
                "",
            ).strip()

            link = entry.get(
                "link",
                "",
            ).strip()

            if not title or not link:
                continue

            entry_source = entry.get("source") or {}
            publisher = (
                entry_source.get("title")
                if isinstance(entry_source, dict)
                else None
            )
            source_name = (
                publisher.strip()
                if self.source_name.lower().startswith("google news")
                and isinstance(publisher, str)
                and publisher.strip()
                else self.source_name
            )

            articles.append(
                CollectedArticle(
                    source_name=source_name,
                    source_type="rss",
                    external_id=(
                        entry.get("id")
                        or link
                    ),
                    title=title,
                    url=link,
                    author=entry.get("author"),
                    description=entry.get(
                        "summary"
                    ),
                    raw_content=None,
                    language=self.language,
                    published_at=(
                        self._parse_published_at(
                            entry
                        )
                    ),
                )
            )

        return articles

    @staticmethod
    def _filter_by_window(
        articles: list[CollectedArticle],
        *,
        since_utc: datetime | None,
        until_utc: datetime | None,
    ) -> list[CollectedArticle]:
        filtered: list[CollectedArticle] = []
        undated_count = 0
        for article in articles:
            if article.published_at is None:
                undated_count += 1
                continue
            pub = ensure_utc(article.published_at)
            if since_utc is not None and pub < since_utc:
                continue
            if until_utc is not None and pub > until_utc:
                continue
            article.published_at = pub
            filtered.append(article)
        if undated_count:
            logger.info(
                "Skipped %d undated RSS entries during windowed collection",
                undated_count,
            )
        return filtered

    @staticmethod
    def _parse_published_at(
        entry,
    ) -> datetime | None:
        published = (
            entry.get("published")
            or entry.get("updated")
        )

        if not published:
            return None

        try:
            value = parsedate_to_datetime(
                published
            )

            if value.tzinfo is None:
                value = value.replace(
                    tzinfo=timezone.utc
                )

            return value.astimezone(timezone.utc)

        except (
            TypeError,
            ValueError,
            OverflowError,
        ):
            return None
