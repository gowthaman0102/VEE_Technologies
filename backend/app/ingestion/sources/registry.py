from dataclasses import dataclass
from typing import Literal
from urllib.parse import quote_plus

from app.ingestion.collectors.gdelt import build_gdelt_query
from app.schemas.client_configuration import ClientConfiguration


OPENAI_NEWS_FEED = "https://openai.com/news/rss.xml"

SourceType = Literal["rss", "newsapi", "html_listing", "gdelt"]


@dataclass(frozen=True)
class NewsSource:
    key: str
    name: str
    source_type: SourceType
    url: str | None = None
    query: str | None = None
    language: str = "en"
    enabled: bool = True
    category: str | None = None
    supports_date_windows: bool = True
    query_variants: tuple[str, ...] = ()


NEWS_SOURCES: tuple[NewsSource, ...] = (
    NewsSource(
        key="openai_official_news",
        name="OpenAI Official News",
        source_type="rss",
        url=OPENAI_NEWS_FEED,
        language="en",
        category="company",
        supports_date_windows=True,
    ),
    NewsSource(
        key="google_news_openai",
        name="Google News - OpenAI",
        source_type="rss",
        url=(
            "https://news.google.com/rss/search"
            "?q=%22OpenAI%22&hl=en-US&gl=US&ceid=US:en"
        ),
        language="en",
        category="company",
    ),
    NewsSource(
        key="google_news_openai_chatgpt",
        name="Google News - OpenAI ChatGPT",
        source_type="rss",
        url=(
            "https://news.google.com/rss/search"
            "?q=%22OpenAI%22+ChatGPT&hl=en-US&gl=US&ceid=US:en"
        ),
        language="en",
        category="company",
    ),
    NewsSource(
        key="google_news_openai_research_safety",
        name="Google News - OpenAI Research and Safety",
        source_type="rss",
        url=(
            "https://news.google.com/rss/search"
            "?q=%22OpenAI%22+(research+OR+safety+OR+security)"
            "&hl=en-US&gl=US&ceid=US:en"
        ),
        language="en",
        category="company",
    ),
    NewsSource(
        key="google_news_openai_business",
        name="Google News - OpenAI Business and Partnerships",
        source_type="rss",
        url=(
            "https://news.google.com/rss/search"
            "?q=%22OpenAI%22+(partnership+OR+Microsoft+OR+enterprise+OR+acquisition)"
            "&hl=en-US&gl=US&ceid=US:en"
        ),
        language="en",
        category="company",
    ),
    NewsSource(
        key="newsapi_openai",
        name="NewsAPI - OpenAI",
        source_type="newsapi",
        query='"OpenAI"',
        language="en",
        category="company",
    ),
    NewsSource(
        key="newsapi_openai_chatgpt",
        name="NewsAPI - OpenAI ChatGPT",
        source_type="newsapi",
        query='"OpenAI" AND ChatGPT',
        language="en",
        category="company",
    ),
)


def get_enabled_sources() -> list[NewsSource]:
    return [
        source
        for source in NEWS_SOURCES
        if source.enabled
    ]


def get_source(
    key: str,
) -> NewsSource | None:
    return next(
        (
            source
            for source in NEWS_SOURCES
            if source.key == key
        ),
        None,
    )


def _build_google_news_variants(
    company_name: str,
    aliases: list[str],
    topics: list[str],
) -> tuple[str, ...]:
    variants: list[str] = []
    seen: set[str] = set()

    for alias in aliases:
        clean = alias.strip()
        if not clean:
            continue
        expr = f'"{clean}"'
        if expr.casefold() not in seen:
            seen.add(expr.casefold())
            variants.append(expr)

    primary = f'"{company_name.strip()}"' if company_name.strip() else (variants[0] if variants else "")
    if primary and topics:
        chunk_size = 3
        for idx in range(0, min(len(topics), 12), chunk_size):
            batch = [f'"{t}"' for t in topics[idx : idx + chunk_size] if t.strip()]
            if not batch:
                continue
            topic_expr = " OR ".join(batch)
            expr = f"{primary} ({topic_expr})" if len(batch) > 1 else f"{primary} {topic_expr}"
            if expr.casefold() not in seen:
                seen.add(expr.casefold())
                variants.append(expr)

    return tuple(variants)


def get_sources_for_config(
    config: ClientConfiguration,
    *,
    include_gdelt: bool = False,
    include_newsapi: bool = True,
) -> list[NewsSource]:
    """Build shared source adapters from client data, never client code."""
    sources: list[NewsSource] = []
    source_config = config.sources
    cleaned_aliases = [alias.strip() for alias in config.aliases if alias and alias.strip()]
    query_terms = [f'"{alias}"' for alias in cleaned_aliases]
    topic_terms = [topic.strip() for topic in config.monitoring_topics if topic.strip()]
    query = " OR ".join(query_terms)

    if source_config.google_news_enabled and query:
        encoded_query = quote_plus(query)
        variants = _build_google_news_variants(
            config.company_name,
            cleaned_aliases,
            topic_terms,
        )
        sources.append(
            NewsSource(
                key="google_news_company",
                name=f"Google News - {config.company_name}",
                source_type="rss",
                url=(
                    "https://news.google.com/rss/search"
                    f"?q={encoded_query}&hl=en-US&gl=US&ceid=US:en"
                ),
                category="company",
                supports_date_windows=True,
                query_variants=variants,
            )
        )

    if include_gdelt and cleaned_aliases:
        sources.append(
            NewsSource(
                key="gdelt_company",
                name=f"GDELT - {config.company_name}",
                source_type="gdelt",
                query=build_gdelt_query(cleaned_aliases, language="english"),
                language="en",
                category="company",
                supports_date_windows=True,
            )
        )

    if include_newsapi and source_config.newsapi_enabled and query:
        sources.append(
            NewsSource(
                key="newsapi_company",
                name=f"NewsAPI - {config.company_name}",
                source_type="newsapi",
                query=query,
                category="company",
                supports_date_windows=True,
            )
        )

    for index, source_url in enumerate(source_config.official_sources):
        sources.append(
            NewsSource(
                key=f"official_company_{index}",
                name=f"{config.company_name} Official Source {index + 1}",
                source_type="rss",
                url=source_url,
                category="official",
                supports_date_windows=source_url == OPENAI_NEWS_FEED,
            )
        )

    excluded = {item.lower() for item in source_config.excluded_sources}
    return [
        source
        for source in sources
        if source.name.lower() not in excluded
        and source.key.lower() not in excluded
    ]


def resolve_runtime_sources(
    config: ClientConfiguration,
    *,
    include_gdelt: bool,
    include_newsapi: bool,
    newsapi_api_key: str | None = None,
) -> list[NewsSource]:
    use_newsapi = bool(include_newsapi and newsapi_api_key and newsapi_api_key.strip())
    return get_sources_for_config(
        config,
        include_gdelt=include_gdelt,
        include_newsapi=use_newsapi,
    )
