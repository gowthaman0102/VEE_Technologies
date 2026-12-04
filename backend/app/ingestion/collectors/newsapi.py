import logging
from datetime import datetime, timezone

import httpx

from app.ingestion.collectors.base import BaseCollector, SourceWarningError
from app.ingestion.filters import ensure_utc
from app.ingestion.types import CollectedArticle

logger = logging.getLogger(__name__)


class NewsAPIPlanLimitError(SourceWarningError):
    """Raised when NewsAPI Developer plan limits (426/429/maximumResultsReached) trigger."""


class NewsAPICollector(BaseCollector):
    """Collect news articles using the NewsAPI Everything endpoint."""

    def __init__(
        self,
        api_key: str,
        query: str,
        base_url: str = "https://newsapi.org/v2",
        language: str = "en",
        page_size: int = 100,
        timeout: float = 15.0,
        max_pages: int = 1,
    ) -> None:
        if not api_key.strip():
            raise ValueError("NewsAPI API key is required")

        if not query.strip():
            raise ValueError("NewsAPI query is required")

        self.api_key = api_key
        self.query = query
        self.base_url = base_url.rstrip("/")
        self.language = language
        self.page_size = min(max(page_size, 1), 100)
        self.timeout = timeout
        self.max_pages = max(1, max_pages)

    async def collect(
        self,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> list[CollectedArticle]:
        use_window = since is not None or until is not None
        pages_to_fetch = max(self.max_pages, 3) if use_window else 1
        articles: list[CollectedArticle] = []

        async with httpx.AsyncClient(
            timeout=self.timeout,
            headers={"X-Api-Key": self.api_key},
        ) as client:
            for page in range(1, pages_to_fetch + 1):
                params: dict[str, str | int] = {
                    "q": self.query,
                    "language": self.language,
                    "sortBy": "publishedAt",
                    "pageSize": self.page_size,
                }
                if use_window:
                    params["page"] = page
                if since is not None:
                    params["from"] = ensure_utc(since).isoformat()
                if until is not None:
                    params["to"] = ensure_utc(until).isoformat()

                response = await client.get(
                    f"{self.base_url}/everything",
                    params=params,
                )

                status_code = getattr(response, "status_code", 200)
                if status_code in {426, 429}:
                    raise NewsAPIPlanLimitError(
                        f"NewsAPI plan/rate limit reached (HTTP {status_code})."
                    )

                response.raise_for_status()
                payload = response.json()

                if payload.get("status") != "ok":
                    code = payload.get("code", "")
                    message = payload.get(
                        "message",
                        "NewsAPI returned an unsuccessful response",
                    )
                    if code in {"maximumResultsReached", "rateLimited"} or (
                        "developer" in message.lower() and "upgrade" in message.lower()
                    ):
                        raise NewsAPIPlanLimitError(message)
                    raise RuntimeError(message)

                raw_items = payload.get("articles", [])
                for item in raw_items:
                    title = (item.get("title") or "").strip()
                    url = (item.get("url") or "").strip()

                    if not title or not url:
                        continue

                    source = item.get("source") or {}
                    source_name = (
                        source.get("name")
                        or "NewsAPI"
                    )
                    published_at = self._parse_datetime(
                        item.get("publishedAt")
                    )
                    if use_window and published_at is None:
                        continue

                    articles.append(
                        CollectedArticle(
                            source_name=source_name,
                            source_type="newsapi",
                            external_id=url,
                            title=title,
                            url=url,
                            author=item.get("author"),
                            description=item.get("description"),
                            raw_content=item.get("content"),
                            language=self.language,
                            published_at=published_at,
                        )
                    )

                if not use_window or len(raw_items) < self.page_size:
                    break
                total_results = int(payload.get("totalResults") or 0)
                if page * self.page_size >= total_results:
                    break

        return articles

    @staticmethod
    def _parse_datetime(
        value: str | None,
    ) -> datetime | None:
        if not value:
            return None

        try:
            parsed = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
            if parsed.tzinfo is None:
                return parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except ValueError:
            return None
