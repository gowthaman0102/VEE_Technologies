import asyncio
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from unittest.mock import AsyncMock
import httpx
import pytest

from app.ingestion.archive import parse_news, public_url, retry_seconds, ProviderFailure, fetch
from app.services.ingestion_catchup_service import bounds, day_status, progress
from app.ingestion.types import CollectedArticle
from app.services.active_company_profile_service import ActiveCompanyProfile
from app.services.pre_ingestion_validation_service import validate_article_for_company


@pytest.mark.parametrize("days", [1, 5, 42, 73, 366, 1100])
def test_absence_counts_closed_dates_only(days):
    today = date(2026, 12, 13)
    first = today - timedelta(days=days)
    states = {today: ["partial"]}
    assert progress(first, today, states)["pending"] == days
    for i in range(days):
        states[first + timedelta(days=i)] = ["complete_no_results"]
    result = progress(first, today, states)
    assert result["windows_done"] == days and result["percent"] == 100
    assert result["contiguous_date"] == "2026-12-12"


def test_gap_before_newer_coverage():
    states = {date(2026, 11, i): ["complete"] for i in (1, 10)}
    result = progress(date(2026, 11, 1), date(2026, 11, 11), states)
    assert result["pending"] == 8 and result["percent"] == 20
    assert result["contiguous_date"] == "2026-11-01"


@pytest.mark.parametrize(
    "state",
    [
        "partial",
        "in_progress",
        "retry_pending",
        "source_unavailable",
        "failed",
        "outside_provider_retention",
    ],
)
def test_incomplete_sources_are_not_empty_successes(state):
    assert day_status(["complete_no_results", state]) == state


@pytest.mark.parametrize(
    "day,hours", [("2024-02-29", 24), ("2025-12-31", 24), ("2026-03-08", 23), ("2026-11-01", 25)]
)
def test_local_calendar(day, hours):
    zone = ZoneInfo("America/New_York")
    d = date.fromisoformat(day)
    start, end = bounds(d, zone)
    assert end == bounds(d + timedelta(days=1), zone)[0]
    assert (end - start).total_seconds() == hours * 3600


def test_dense_archive_splits_and_serializes_cursor():
    start, end = bounds(date(2026, 11, 1), timezone.utc)
    result = parse_news(dict(status="ok", totalResults=120, articles=[]), start, end, {})
    assert result.cursor["remaining"] == [[result.cursor["end"], end.isoformat()]]
    cut = datetime.fromisoformat(result.cursor["end"])
    assert start < cut < end
    empty = parse_news(dict(status="ok", totalResults=0, articles=[]), start, cut, result.cursor)
    assert empty.cursor["start"] == cut.isoformat() and not empty.partial


def test_page_resume_and_incomplete_final_response():
    start = datetime(2026, 11, 1, tzinfo=timezone.utc)
    end = start + timedelta(hours=1)
    entry = dict(title="Fixture", url="https://example.invalid", publishedAt=start.isoformat())
    first = parse_news(dict(status="ok", totalResults=101, articles=[entry] * 100), start, end, {})
    assert first.cursor["page"] == 2
    assert parse_news(
        dict(status="ok", totalResults=101, articles=[]), start, end, first.cursor
    ).partial
    last = parse_news(dict(status="ok", totalResults=101, articles=[entry]), start, end, first.cursor)
    assert not last.partial and not last.cursor
    entry["publishedAt"] = end.isoformat()
    assert parse_news(dict(status="ok", totalResults=1, articles=[entry]), start, end, {}).partial


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "https://[::1]/",
        "http://169.254.169.254/",
        "file:///test",
        "http://user@example.org/",
    ],
)
def test_unsafe_article_addresses(url):
    assert not asyncio.run(public_url(url))


@pytest.mark.asyncio
async def test_retry_after_and_server_failure(monkeypatch):
    monkeypatch.setattr("app.ingestion.archive.public_url", AsyncMock(return_value=True))
    assert retry_seconds("bad") == 0
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(429, headers={"Retry-After": "420"}))
    ) as client:
        with pytest.raises(ProviderFailure) as failure:
            await fetch(client, "https://example.invalid", provider=True)
        assert failure.value.retry_after == 420
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(500))
    ) as client:
        with pytest.raises(httpx.HTTPStatusError):
            await fetch(client, "https://example.invalid", provider=True)


@pytest.mark.asyncio
async def test_company_metadata_filter():
    profile = ActiveCompanyProfile(42, "Fixture", ["Fixture"])
    item = CollectedArticle(
        source_name="Test",
        source_type="rss",
        title="Different company",
        url="https://example.invalid",
        published_at=datetime.now(timezone.utc),
    )
    assert not (await validate_article_for_company(item, profile, metadata_only=True)).accepted
    item.title = "Fixture announces results"
    assert (await validate_article_for_company(item, profile, metadata_only=True)).accepted
