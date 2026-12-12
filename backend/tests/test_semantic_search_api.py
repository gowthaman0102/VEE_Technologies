from datetime import datetime, timezone
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.api.v1 import semantic_search
from app.main import app
from app.services.semantic_search_service import (
    SemanticSearchResult,
)


client = TestClient(app)


def test_semantic_search_api(
    monkeypatch,
):
    search_mock = AsyncMock(
        return_value=[
            SemanticSearchResult(
                article_id=10,
                publisher_name="Example News",
                collected_at=datetime(2026, 9, 10, tzinfo=timezone.utc),
                title="PayU faces RBI review",
                source_name="test-source",
                url="https://example.com/10",
                published_at=datetime(
                    2026,
                    9,
                    9,
                    tzinfo=timezone.utc,
                ),
                distance=0.10,
                similarity=0.90,
            ),
            SemanticSearchResult(
                article_id=11,
                title="India digital payments grow",
                source_name="test-source",
                url="https://example.com/11",
                published_at=None,
                distance=0.20,
                similarity=0.80,
            ),
        ]
    )

    monkeypatch.setattr(
        semantic_search,
        "semantic_search",
        search_mock,
    )

    response = client.post(
        "/api/v1/semantic-search?company_id=1",
        json={
            "query": "  PayU RBI regulation  ",
            "limit": 5,
            "minimum_similarity": 0.7,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["query"] == "PayU RBI regulation"
    assert data["count"] == 2
    assert len(data["results"]) == 2

    assert data["results"][0]["article_id"] == 10
    assert data["results"][0]["publisher_name"] == "Example News"
    assert data["results"][0]["collected_at"].startswith("2026-09-10")
    assert data["results"][0]["similarity"] == 0.90

    args = search_mock.await_args.args
    kwargs = search_mock.await_args.kwargs

    assert args[1] == "  PayU RBI regulation  "
    assert kwargs["limit"] == 5
    assert kwargs["minimum_similarity"] == 0.7


def test_semantic_search_api_default_values(
    monkeypatch,
):
    search_mock = AsyncMock(
        return_value=[]
    )

    monkeypatch.setattr(
        semantic_search,
        "semantic_search",
        search_mock,
    )

    response = client.post(
        "/api/v1/semantic-search?company_id=1",
        json={
            "query": "PayU"
        },
    )

    assert response.status_code == 200
    assert response.json()["count"] == 0

    kwargs = search_mock.await_args.kwargs

    assert kwargs["limit"] == 10
    assert kwargs["minimum_similarity"] is None


def test_semantic_search_api_no_active_company(monkeypatch):
    async def fake_get_active_company_profile(db):
        return None

    monkeypatch.setattr(
        semantic_search,
        "get_active_company_profile",
        fake_get_active_company_profile,
    )

    response = client.post(
        "/api/v1/semantic-search",
        json={
            "query": "PayU",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "No active company configured."


def test_semantic_search_api_rejects_empty_query():
    response = client.post(
        "/api/v1/semantic-search?company_id=1",
        json={
            "query": ""
        },
    )

    assert response.status_code == 422


def test_semantic_search_api_rejects_limit_too_small():
    response = client.post(
        "/api/v1/semantic-search?company_id=1",
        json={
            "query": "PayU",
            "limit": 0,
        },
    )

    assert response.status_code == 422


def test_semantic_search_api_rejects_limit_too_large():
    response = client.post(
        "/api/v1/semantic-search?company_id=1",
        json={
            "query": "PayU",
            "limit": 101,
        },
    )

    assert response.status_code == 422


def test_semantic_search_api_rejects_similarity_above_one():
    response = client.post(
        "/api/v1/semantic-search?company_id=1",
        json={
            "query": "PayU",
            "minimum_similarity": 1.1,
        },
    )

    assert response.status_code == 422


def test_semantic_search_api_rejects_similarity_below_minus_one():
    response = client.post(
        "/api/v1/semantic-search?company_id=1",
        json={
            "query": "PayU",
            "minimum_similarity": -1.1,
        },
    )

    assert response.status_code == 422

def test_semantic_search_api_passes_filters(
    monkeypatch,
):
    search_mock = AsyncMock(return_value=[])

    monkeypatch.setattr(
        semantic_search,
        "semantic_search",
        search_mock,
    )

    response = client.post(
        (
            "/api/v1/semantic-search"
            "?company_id=2"
            "&start=2026-09-01T00:00:00Z"
            "&end=2026-09-17T00:00:00Z"
            "&source_name=Reuters"
            "&sentiment=negative"
            "&risk_level=high"
            "&business_impact=regulatory"
            "&event_type=enforcement"
            "&event_cluster_id=7"
        ),
        json={
            "query": "regulatory risk",
            "limit": 25,
            "minimum_similarity": 0.7,
        },
    )

    assert response.status_code == 200

    kwargs = search_mock.await_args.kwargs
    filters = kwargs["filters"]

    assert kwargs["company_id"] == 2
    assert kwargs["limit"] == 25
    assert kwargs["minimum_similarity"] == 0.7

    assert filters.start is not None
    assert filters.end is not None
    assert filters.source_name == "Reuters"
    assert filters.sentiment == "negative"
    assert filters.risk_level == "high"
    assert filters.business_impact == "regulatory"
    assert filters.event_type == "enforcement"
    assert filters.event_cluster_id == 7


def test_semantic_search_api_rejects_invalid_time_window(
    monkeypatch,
):
    search_mock = AsyncMock(return_value=[])

    monkeypatch.setattr(
        semantic_search,
        "semantic_search",
        search_mock,
    )

    response = client.post(
        (
            "/api/v1/semantic-search"
            "?company_id=2"
            "&start=2026-09-17T00:00:00Z"
            "&end=2026-09-01T00:00:00Z"
        ),
        json={
            "query": "regulatory risk",
        },
    )

    assert response.status_code == 422
    search_mock.assert_not_awaited()

def test_semantic_search_api_returns_enriched_fields(
    monkeypatch,
):
    search_mock = AsyncMock(
        return_value=[
            SemanticSearchResult(
                article_id=10,
                title="RBI regulatory update",
                source_name="Reuters",
                url="https://example.com/10",
                published_at=None,
                distance=0.10,
                similarity=0.90,
                event_type="regulatory_action",
                sentiment="negative",
                risk_level="high",
                risk_score=82.5,
                business_impact="regulatory",
                event_cluster_id=7,
            )
        ]
    )

    monkeypatch.setattr(
        semantic_search,
        "semantic_search",
        search_mock,
    )

    response = client.post(
        "/api/v1/semantic-search?company_id=2",
        json={
            "query": "RBI regulation",
        },
    )

    assert response.status_code == 200

    result = response.json()["results"][0]

    assert result["article_id"] == 10
    assert result["similarity"] == 0.90
    assert result["event_type"] == "regulatory_action"
    assert result["sentiment"] == "negative"
    assert result["risk_level"] == "high"
    assert result["risk_score"] == 82.5
    assert result["business_impact"] == "regulatory"
    assert result["event_cluster_id"] == 7
