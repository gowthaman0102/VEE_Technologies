import asyncio
import logging
import random
import time
from datetime import datetime, timedelta, timezone

import httpx

from app.ingestion.collectors.base import BaseCollector, SourceWarningError
from app.ingestion.filters import ensure_utc
from app.ingestion.types import CollectedArticle
from app.processing.normalization import canonicalize_url

logger = logging.getLogger(__name__)


class GDELTRateLimitError(SourceWarningError):
    """Raised when GDELT DOC 2.0 rate-limits or transiently rejects requests."""


def build_gdelt_query(aliases: list[str], *, language: str | None = "english") -> str:
    cleaned = [alias.strip().replace('"', "") for alias in aliases if alias and alias.strip()]
    # Prefer concise, punctuation-free terms alongside quoted phrases to keep GDELT parser happy.
    unique: list[str] = []
    seen: set[str] = set()
    for term in cleaned:
        key = term.casefold()
        if key not in seen:
            seen.add(key)
            unique.append(term)
    if not unique:
        raise ValueError("At least one GDELT alias or query term is required")

    if len(unique) == 1:
        expr = f'"{unique[0]}"' if " " in unique[0] or "," in unique[0] else unique[0]
    else:
        parts = [f'"{t}"' if " " in t or "," in t else t for t in unique]
        expr = "(" + " OR ".join(parts) + ")"

    if language:
        lang_token = language.strip().lower()
        if lang_token == "en":
            lang_token = "english"
        return f"{expr} sourcelang:{lang_token}"
    return expr


class GDELTCollector(BaseCollector):
    """Collect historical and recent articles from the free GDELT DOC 2.0 API."""

    _rate_lock: asyncio.Lock | None = None
    _last_request_monotonic: float = 0.0

    def __init__(
        self,
        query: str,
        source_name: str = "GDELT",
        *,
        base_url: str = "https://api.gdeltproject.org/api/v2/doc/doc",
        language: str = "en",
        max_records: int = 250,
        timeout: float = 25.0,
        min_interval_seconds: float = 5.5,
        max_retries: int = 3,
    ) -> None:
        if not query.strip():
            raise ValueError("GDELT query is required")
        self.query = query.strip()
        self.source_name = source_name
        self.base_url = base_url
        self.language = language
        self.max_records = min(max(max_records, 1), 250)
        self.timeout = timeout
        self.min_interval_seconds = max(0.0, float(min_interval_seconds))
        self.max_retries = max(1, max_retries)

    @classmethod
    def _get_lock(cls) -> asyncio.Lock:
        if cls._rate_lock is None:
            cls._rate_lock = asyncio.Lock()
        return cls._rate_lock

    async def _respect_rate_limit(self) -> None:
        if self.min_interval_seconds <= 0:
            return
        lock = self._get_lock()
        async with lock:
            elapsed = time.monotonic() - type(self)._last_request_monotonic
            wait = self.min_interval_seconds - elapsed
            if wait > 0:
                await asyncio.sleep(wait)
            type(self)._last_request_monotonic = time.monotonic()

    async def collect(
        self,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> list[CollectedArticle]:
        now = datetime.now(timezone.utc)
        end_dt = ensure_utc(until) if until is not None else now
        start_dt = (
            ensure_utc(since)
            if since is not None
            else end_dt - timedelta(hours=24)
        )

        params = {
            "query": self.query,
            "mode": "ArtList",
            "maxrecords": str(self.max_records),
            "format": "json",
            "sort": "DateDesc",
            "startdatetime": start_dt.strftime("%Y%m%d%H%M%S"),
            "enddatetime": end_dt.strftime("%Y%m%d%H%M%S"),
        }

        payload = await self._request_with_backoff(params)
        raw_items = payload.get("articles") or []
        articles: list[CollectedArticle] = []
        undated = 0

        for item in raw_items:
            title = (item.get("title") or "").strip()
            url = (item.get("url") or "").strip()
            if not title or not url:
                continue

            seendate = self._parse_seendate(item.get("seendate"))
            if seendate is None:
                undated += 1
                if since is not None or until is not None:
                    continue

            domain = (item.get("domain") or "").strip()
            source_label = domain or self.source_name
            canonical = canonicalize_url(url)

            articles.append(
                CollectedArticle(
                    source_name=source_label,
                    source_type="gdelt",
                    external_id=url,
                    title=title,
                    url=url,
                    canonical_url=canonical or None,
                    author=None,
                    description=None,
                    raw_content=None,
                    language=self.language,
                    published_at=seendate,
                    published_at_is_approximate=True,
                )
            )

        if articles:
            logger.info(
                "GDELT mapped %d articles (seendate is approximate published_at; skipped %d undated) for %s..%s",
                len(articles),
                undated,
                start_dt.isoformat(),
                end_dt.isoformat(),
            )
        return articles

    async def _request_with_backoff(self, params: dict[str, str]) -> dict:
        last_reason = "GDELT request failed"

        async with httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True,
        ) as client:
            for attempt in range(self.max_retries):
                await self._respect_rate_limit()
                try:
                    response = await client.get(self.base_url, params=params)
                except httpx.HTTPError as exc:
                    last_reason = f"GDELT HTTP error: {exc}"
                    if attempt + 1 >= self.max_retries:
                        raise GDELTRateLimitError(last_reason) from exc
                    await asyncio.sleep(self._backoff_seconds(attempt, None))
                    continue

                status_code = getattr(response, "status_code", 200)
                if status_code == 429 or status_code >= 500:
                    last_reason = (
                        f"GDELT rate limited/unavailable (HTTP {status_code}): "
                        f"{(response.text or '')[:160].strip()}"
                    )
                    if attempt + 1 >= self.max_retries:
                        raise GDELTRateLimitError(last_reason)
                    retry_after = self._parse_retry_after(
                        response.headers.get("Retry-After")
                        if hasattr(response, "headers")
                        else None
                    )
                    await asyncio.sleep(self._backoff_seconds(attempt, retry_after))
                    continue

                response.raise_for_status()
                text = (getattr(response, "text", "") or "").strip()
                if not text:
                    return {"articles": []}

                try:
                    data = response.json()
                except ValueError as exc:
                    if "limit requests" in text.lower():
                        last_reason = f"GDELT rate limited: {text[:160]}"
                        if attempt + 1 >= self.max_retries:
                            raise GDELTRateLimitError(last_reason) from exc
                        await asyncio.sleep(self._backoff_seconds(attempt, None))
                        continue
                    logger.warning("GDELT returned non-JSON response: %s", text[:200])
                    return {"articles": []}

                return data if isinstance(data, dict) else {"articles": []}

        raise GDELTRateLimitError(last_reason)

    def _backoff_seconds(self, attempt: int, retry_after: float | None) -> float:
        base = max(self.min_interval_seconds, 5.0) * (2**attempt)
        jitter = random.uniform(0.25, 1.25)
        if retry_after is not None:
            return max(retry_after, base) + jitter
        return base + jitter

    @staticmethod
    def _parse_retry_after(header: str | None) -> float | None:
        if not header:
            return None
        try:
            return max(0.0, float(header.strip()))
        except ValueError:
            return None

    @staticmethod
    def _parse_seendate(value: str | None) -> datetime | None:
        if not value:
            return None
        cleaned = value.strip()
        for fmt in ("%Y%m%dT%H%M%SZ", "%Y%m%d%H%M%S"):
            try:
                return datetime.strptime(cleaned, fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        try:
            parsed = datetime.fromisoformat(cleaned.replace("Z", "+00:00"))
            return ensure_utc(parsed)
        except ValueError:
            return None
