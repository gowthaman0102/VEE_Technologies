from app.ingestion.collectors import (
    BaseCollector,
    GDELTCollector,
    HTMLListingCollector,
    NewsAPICollector,
    RSSCollector,
)
from app.ingestion.sources.registry import NewsSource


def build_collector(
    source: NewsSource,
    *,
    newsapi_api_key: str | None = None,
    newsapi_base_url: str = "https://newsapi.org/v2",
    gdelt_min_interval_seconds: float = 5.5,
) -> BaseCollector:
    if source.source_type == "html_listing":
        if not source.url:
            raise ValueError(
                f"HTML listing source '{source.key}' requires a URL"
            )

        return HTMLListingCollector(
            listing_url=source.url,
            source_name=source.name,
            language=source.language,
        )

    if source.source_type == "rss":
        if not source.url:
            raise ValueError(
                f"RSS source '{source.key}' requires a URL"
            )

        variants = list(getattr(source, "query_variants", ()) or ())
        return RSSCollector(
            feed_url=source.url,
            source_name=source.name,
            language=source.language,
            query_variants=variants or None,
        )

    if source.source_type == "gdelt":
        if not source.query:
            raise ValueError(
                f"GDELT source '{source.key}' requires a query"
            )

        return GDELTCollector(
            query=source.query,
            source_name=source.name,
            language=source.language,
            min_interval_seconds=gdelt_min_interval_seconds,
        )

    if source.source_type == "newsapi":
        if not source.query:
            raise ValueError(
                f"NewsAPI source '{source.key}' requires a query"
            )

        if not newsapi_api_key:
            raise ValueError(
                "NewsAPI API key is required"
            )

        return NewsAPICollector(
            api_key=newsapi_api_key,
            query=source.query,
            base_url=newsapi_base_url,
            language=source.language,
        )

    raise ValueError(
        f"Unsupported source type: {source.source_type}"
    )
