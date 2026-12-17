import pytest

from app.ingestion.collectors import (
    NewsAPICollector,
    RSSCollector,
)
from app.ingestion.sources import (
    NEWS_SOURCES,
    NewsSource,
    build_collector,
    get_enabled_sources,
    get_source,
)


def test_registry_contains_expected_sources():
    keys = {
        source.key
        for source in NEWS_SOURCES
    }

    assert "openai_official_news" in keys
    assert "google_news_openai" in keys
    assert "google_news_openai_chatgpt" in keys
    assert "google_news_openai_research_safety" in keys
    assert "google_news_openai_business" in keys
    assert "newsapi_openai" in keys
    assert "newsapi_openai_chatgpt" in keys
    assert len(keys) == 7


def test_get_source():
    source = get_source(
        "openai_official_news"
    )

    assert source is not None
    assert source.source_type == "rss"
    assert source.url == "https://openai.com/news/rss.xml"
    assert source.category == "company"


def test_get_enabled_sources():
    sources = get_enabled_sources()

    assert len(sources) == 7
    assert all(
        source.enabled
        for source in sources
    )


def test_build_html_listing_collector():
    source = NewsSource(
        key="vee_official_newsroom",
        name="VEE Technologies Official Newsroom",
        source_type="html_listing",
        url="https://www.veetechnologies.com/newsroom/press-releases.htm",
    )

    collector = build_collector(source)

    assert collector.__class__.__name__ == "HTMLListingCollector"


def test_build_rss_collector():
    source = NewsSource(
        key="rss_test",
        name="RSS Test",
        source_type="rss",
        url="https://example.com/feed.xml",
    )

    collector = build_collector(source)

    assert isinstance(
        collector,
        RSSCollector,
    )


def test_build_newsapi_collector():
    source = NewsSource(
        key="newsapi_test",
        name="NewsAPI Test",
        source_type="newsapi",
        query='"VEE Technologies"',
    )

    collector = build_collector(
        source,
        newsapi_api_key="test-key",
    )

    assert isinstance(
        collector,
        NewsAPICollector,
    )


def test_google_news_openai_source():
    source = get_source(
        "google_news_openai"
    )

    assert source is not None
    assert source.source_type == "rss"
    assert source.url is not None
    assert "news.google.com/rss/search" in source.url
    assert "%22OpenAI%22" in source.url
    assert source.category == "company"


def test_newsapi_openai_source():
    source = get_source(
        "newsapi_openai"
    )

    assert source is not None
    assert source.source_type == "newsapi"
    assert source.query == '"OpenAI"'
    assert source.category == "company"


def test_rss_source_requires_url():
    source = NewsSource(
        key="bad_rss",
        name="Bad RSS",
        source_type="rss",
    )

    with pytest.raises(
        ValueError,
        match="requires a URL",
    ):
        build_collector(source)


def test_newsapi_source_requires_query():
    source = NewsSource(
        key="bad_newsapi",
        name="Bad NewsAPI",
        source_type="newsapi",
    )

    with pytest.raises(
        ValueError,
        match="requires a query",
    ):
        build_collector(
            source,
            newsapi_api_key="test-key",
        )


def test_newsapi_source_requires_api_key():
    source = NewsSource(
        key="newsapi_no_key",
        name="NewsAPI No Key",
        source_type="newsapi",
        query='"VEE Technologies"',
    )

    with pytest.raises(
        ValueError,
        match="API key is required",
    ):
        build_collector(source)



@pytest.mark.asyncio
async def test_official_snapshot_honors_publication_boundaries_and_stays_partial(monkeypatch):
    from datetime import datetime, timezone, timedelta
    from unittest.mock import AsyncMock
    from app.ingestion import archive
    raw = b"""<rss version="2.0"><channel><title>Fixture</title>
      <item><title>First</title><link>https://example.invalid/a</link>
      <pubDate>Thu, 01 Jan 2026 00:00:00 GMT</pubDate></item>
      <item><title>Second</title><link>https://example.invalid/b</link>
      <pubDate>Fri, 02 Jan 2026 00:00:00 GMT</pubDate></item>
    </channel></rss>"""
    fetch=AsyncMock(return_value=(raw,archive.OPENAI_NEWS_FEED))
    monkeypatch.setattr(archive,"fetch",fetch)
    monkeypatch.setattr(archive,"_official_snapshot",None)
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    for title in ("First","Second"):
        end=start+timedelta(days=1)
        page=await archive.archive_page(get_source("openai_official_news"),start,end,{})
        assert page.partial and [a.title for a in page.items]==[title]
        start=end
    fetch.assert_awaited_once()
