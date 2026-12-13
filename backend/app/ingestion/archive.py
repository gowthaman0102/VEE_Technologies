"""One bounded archive page. A continuation never constitutes coverage."""

import asyncio
import time
from app.ingestion.sources.registry import OPENAI_NEWS_FEED
from dataclasses import dataclass
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import ipaddress
import socket
from urllib.parse import urlsplit, urljoin

import feedparser
import httpx

from app.core.config import settings
from app.ingestion.collectors.newsapi import NewsAPICollector
from app.ingestion.collectors.rss import RSSCollector, build_google_news_window_url
from app.ingestion.types import CollectedArticle


class ProviderFailure(Exception):
    def __init__(self, reason, retry_after=0, status="retry_pending"):
        self.reason, self.retry_after, self.status = reason, retry_after, status
        super().__init__(reason)


def retry_seconds(value):
    if not value:
        return 0
    try:
        return min(31536000, max(0, int(value)))
    except ValueError:
        try:
            return min(
                31536000,
                max(
                    0,
                    int((parsedate_to_datetime(value) - datetime.now(timezone.utc)).total_seconds())
                    + 1,
                ),
            )
        except (ValueError, TypeError, OverflowError):
            return 0


async def public_url(url):
    try:
        parsed = urlsplit(url)
        if (
            parsed.scheme not in ("https", "http")
            or not parsed.hostname
            or parsed.username is not None
            or parsed.port not in (None, 80, 443)
            or "\\" in url
            or httpx.URL(url).host.lower() != parsed.hostname.lower()
        ):
            return False
        answers = await asyncio.wait_for(
            asyncio.get_running_loop().getaddrinfo(
                parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM
            ),
            4,
        )
        return bool(answers) and all(
            ipaddress.ip_address(a[4][0]).is_global and not ipaddress.ip_address(a[4][0]).is_multicast
            for a in answers
        )
    except (ValueError, OSError, httpx.InvalidURL):
        return False


async def fetch(client, url, *, headers=None, provider=False):
    for _ in range(5):
        if not await public_url(url):
            raise httpx.RequestError("Unsafe or unresolved destination")
        async with client.stream("GET", url, headers=headers, follow_redirects=False) as response:
            if provider and response.status_code == 429:
                raise ProviderFailure(
                    "rate_limited", retry_seconds(response.headers.get("retry-after"))
                )
            if response.is_redirect and not provider and response.headers.get("location"):
                url = urljoin(url, response.headers["location"])
                continue
            if provider and response.status_code in (401, 403, 426):
                raise ProviderFailure("archive_access_denied", status="source_unavailable")
            response.raise_for_status()
            body = bytearray()
            async for part in response.aiter_bytes(65536):
                body.extend(part)
                if len(body) > 3_000_000:
                    raise httpx.RequestError("Response too large")
            return bytes(body), str(response.url)
    raise httpx.RequestError("Redirect limit")


@dataclass
class Page:
    items: list
    cursor: dict | None = None
    partial: bool = False

    async def collect(self, **kwargs):
        return self.items


def parse_news(payload, start, end, cursor):
    raw = payload.get("articles")
    total = payload.get("totalResults")
    if payload.get("status") != "ok" or not isinstance(raw, list) or type(total) != int or total < 0:
        raise ProviderFailure("invalid_response")
    page = cursor.get("page", 1)
    remaining = cursor.get("remaining", [])
    if total > 100 and (end - start).total_seconds() > 3600 and page == 1:
        mid = start + (end - start) / 2
        return Page(
            [],
            {
                "start": start.isoformat(),
                "end": mid.isoformat(),
                "remaining": [[mid.isoformat(), end.isoformat()], *remaining],
                "incomplete": cursor.get("incomplete", False),
            },
        )
    items = []
    incomplete = total != cursor.get("expected", total) or len(raw) != min(
        100, max(0, total - (page - 1) * 100)
    )
    for item in raw:
        stamp = NewsAPICollector._parse_datetime(item.get("publishedAt"))
        if not stamp or not start <= stamp < end or not item.get("title") or not item.get("url"):
            incomplete = True
        elif start <= stamp < end:
            items.append(
                CollectedArticle(
                    source_name=(item.get("source") or {}).get("name") or "NewsAPI",
                    source_type="newsapi",
                    external_id=item["url"],
                    title=item["title"],
                    url=item["url"],
                    description=item.get("description"),
                    published_at=stamp,
                )
            )
    following = None
    if page * 100 < total and raw and page < 10:
        following = {**cursor, "page": page + 1, "expected": total}
    elif remaining:
        following = {"start": remaining[0][0], "end": remaining[0][1], "remaining": remaining[1:]}
    if page * 100 < total and (not raw or page >= 10):
        incomplete = True
    if following:
        following["incomplete"] = incomplete or cursor.get("incomplete", False)
    return Page(items, following, incomplete or cursor.get("incomplete", False))


async def archive_page(source, start, end, cursor):
    import json

    async with asyncio.timeout(35), httpx.AsyncClient(timeout=15, trust_env=False) as client:
        if source.source_type == "newsapi":
            start = datetime.fromisoformat(cursor["start"]) if "start" in cursor else start
            end = datetime.fromisoformat(cursor["end"]) if "end" in cursor else end
            if settings.newsapi_base_url.rstrip("/") != "https://newsapi.org/v2":
                raise ProviderFailure("unapproved_endpoint", status="source_unavailable")
            url = httpx.URL(
                "https://newsapi.org/v2/everything",
                params={
                    "q": source.query,
                    "from": start.isoformat(),
                    "to": end.isoformat(),
                    "pageSize": 100,
                    "page": cursor.get("page", 1),
                    "language": source.language,
                    "sortBy": "publishedAt",
                },
            )
            body, _ = await fetch(
                client, str(url), headers={"X-Api-Key": settings.newsapi_api_key}, provider=True
            )
            return parse_news(json.loads(body), start, end, cursor)
        official = source.url == OPENAI_NEWS_FEED and source.source_type == "rss"
        if official:
            feed = await official_feed(client)
        else:
            if source.key != "google_news_company" or urlsplit(source.url).hostname != "news.google.com":
                raise ProviderFailure("no_publication_archive", status="source_unavailable")
            variant = cursor.get("variant", 0)
            variants = source.query_variants[:5]
            url = build_google_news_window_url(
                source.url,
                since=start,
                until=end,
                query_override=variants[variant - 1] if variant else None,
            )
            body, _ = await fetch(client, url, provider=True)
            feed = feedparser.parse(body)
            if feed.bozo or not feed.version or not feed.feed.get("title"):
                raise ProviderFailure("invalid_feed")
        items = []
        for item in feed.entries:
            stamp = RSSCollector._parse_published_at({"published": item.get("published")})
            if not stamp or not start <= stamp < end or not item.get("link") or not item.get("title"):
                continue
            items.append(
                CollectedArticle(
                    source_name=(item.get("source") or {}).get("title") or source.name,
                    source_type="rss",
                    language=source.language,
                    external_id=item.get("id") or item.link,
                    title=item.title,
                    url=item.link,
                    description=item.get("summary"),
                    published_at=stamp,
                )
            )
        if official:
            return Page(items, partial=True)
        # Search RSS supplies no exhaustive count, archive retention or continuation.
        if (variant or len(feed.entries) >= 90) and variant < len(variants):
            return Page(items, {"variant": variant + 1}, partial=True)
        return Page(items, partial=True)


# This public snapshot has no tenant inputs. Avoid downloading it once per calendar day.
_official_snapshot = None


async def official_feed(client):
    global _official_snapshot
    if _official_snapshot and time.monotonic() < _official_snapshot[0]:
        return _official_snapshot[1]
    body, _ = await fetch(client, OPENAI_NEWS_FEED, provider=True)
    feed = feedparser.parse(body)
    if feed.bozo or not feed.version or not feed.feed.get("title") or not feed.entries:
        raise ProviderFailure("invalid_feed")
    _official_snapshot = (time.monotonic() + 1800, feed)
    return feed
