from datetime import datetime, timezone
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient

from app.api.v1 import articles
from app.main import app
from app.models.article import Article


client = TestClient(app)


def make_article(
    article_id: int = 1,
) -> Article:
    article = Article(
        id=article_id,
        source_name="Test News",
        source_type="rss",
        external_id=f"test-{article_id}",
        title="PayU test article",
        url=(
            "https://example.com/"
            f"article-{article_id}"
        ),
        author="Test Author",
        description="Test description",
        raw_content=None,
        language="en",
        extraction_status="pending",
        published_at=datetime(
            2026,
            9,
            9,
            10,
            0,
            tzinfo=timezone.utc,
        ),
        collected_at=datetime(
            2026,
            9,
            9,
            10,
            5,
            tzinfo=timezone.utc,
        ),
    )

    return article


def test_list_articles(
    monkeypatch,
):
    article = make_article()

    list_mock = AsyncMock(
        return_value=[article]
    )

    monkeypatch.setattr(
        articles,
        "list_articles",
        list_mock,
    )

    response = client.get(
        "/api/v1/articles?limit=10"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["id"] == 1
    assert data[0]["title"] == (
        "PayU test article"
    )
    assert data[0]["source_name"] == (
        "Test News"
    )

    list_mock.assert_awaited_once()

    assert (
        list_mock.await_args.kwargs["limit"]
        == 10
    )


def test_get_article(
    monkeypatch,
):
    article = make_article(
        article_id=25
    )

    monkeypatch.setattr(articles, "get_active_company_profile", AsyncMock(return_value=None))
    get_mock = AsyncMock(
        return_value=article
    )

    monkeypatch.setattr(
        articles,
        "get_article",
        get_mock,
    )

    response = client.get(
        "/api/v1/articles/25"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == 25
    assert data["external_id"] == "test-25"

    get_mock.assert_awaited_once()


def test_get_missing_article(
    monkeypatch,
):
    get_mock = AsyncMock(
        return_value=None
    )

    monkeypatch.setattr(
        articles,
        "get_article",
        get_mock,
    )

    response = client.get(
        "/api/v1/articles/999999"
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Article not found"
    }


def test_article_limit_too_small():
    response = client.get(
        "/api/v1/articles?limit=0"
    )

    assert response.status_code == 422


def test_article_limit_too_large():
    response = client.get(
        "/api/v1/articles?limit=501"
    )

    assert response.status_code == 422


def test_get_article_includes_intelligence_enrichments(monkeypatch):
    from unittest.mock import MagicMock

    article = make_article(article_id=42)
    article.company_id = 3

    async def fake_load_enrichments(db, *, article_id, company_id):
        assert article_id == 42
        assert company_id == 3
        return {
            "sentiment": "positive",
            "risk_level": "medium",
            "risk_score": 56.0,
            "business_impact": "product",
            "event_type": "product_launch",
            "executive_summary": "Executive brief.",
            "summary": "Short summary.",
            "why_it_matters": "Matters to product.",
            "recommended_action": "Monitor launch.",
            "urgency": "medium",
            "escalation_action": "monitor",
            "monitoring_topic": "Product Launch",
            "confidence": 0.85,
            "competitor_mentions": ["Anthropic"],
        }

    from sqlalchemy.ext.asyncio import AsyncSession

    fake_db = MagicMock(spec=AsyncSession)
    fake_db.scalar = AsyncMock(return_value=article)
    app.dependency_overrides[articles.get_db] = lambda: fake_db
    monkeypatch.setattr(articles, "_load_article_enrichments", fake_load_enrichments)
    try:
        response = client.get("/api/v1/articles/42?company_id=3")
    finally:
        app.dependency_overrides.pop(articles.get_db, None)

    assert response.status_code == 200
    data = response.json()
    assert data["risk_level"] == "medium"
    assert data["risk_score"] == 56.0
    assert data["executive_summary"] == "Executive brief."
    assert data["why_it_matters"] == "Matters to product."
    assert data["recommended_action"] == "Monitor launch."
    assert data["monitoring_topic"] == "Product Launch"
    assert data["competitor_mentions"] == ["Anthropic"]


def test_load_article_enrichments_uses_valid_model_columns():
    import asyncio
    from types import SimpleNamespace

    db = AsyncMock()
    db.scalar = AsyncMock(
        side_effect=[
            "positive",
            SimpleNamespace(
                event_type="product_launch",
                urgency="medium",
                confidence=0.8,
                summary="Short summary",
                why_it_matters="Why it matters",
            ),
            SimpleNamespace(
                risk_level="medium",
                risk_score=56.0,
                escalation_action="monitor",
                monitoring_topic="Product Launch",
            ),
            SimpleNamespace(
                executive_summary="Executive brief",
                recommended_action="Continue monitoring",
            ),
            "product",
            ["Anthropic", "Google"],
        ]
    )

    result = asyncio.run(
        articles._load_article_enrichments(db, article_id=5929, company_id=3)
    )

    assert result["sentiment"] == "positive"
    assert result["risk_level"] == "medium"
    assert result["risk_score"] == 56.0
    assert result["executive_summary"] == "Executive brief"
    assert result["why_it_matters"] == "Why it matters"
    assert result["recommended_action"] == "Continue monitoring"
    assert result["competitor_mentions"] == ["Anthropic", "Google"]
    assert db.scalar.await_count == 6
