from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.api.v1 import live
from app.core.celery_app import celery_app
from app.core.config import settings
from app.main import app
from app.services.live_feed_service import publish_live_event


def test_processing_summary_counts_owned_pending_independently_of_legacy_triage():
    with create_engine("sqlite://").connect() as db:
        db.exec_driver_sql("CREATE TABLE articles (id INTEGER, company_id INTEGER, published_at TEXT)")
        db.exec_driver_sql("CREATE TABLE article_triages (id INTEGER, article_id INTEGER, company_id INTEGER)")
        db.exec_driver_sql(
            "INSERT INTO articles VALUES (1,7,NULL),(2,7,NULL),(3,NULL,NULL),(4,8,NULL)"
        )
        # Duplicate, legacy, foreign-owned and other-company classifications.
        db.exec_driver_sql(
            "INSERT INTO article_triages VALUES (1,1,7),(2,1,7),(3,3,7),(4,4,7),(5,2,8)"
        )
        assert db.execute(live._processing_summary(7)).one() == (2, 1, None)
        assert db.execute(live._processing_summary(8)).one() == (0, 1, None)
        assert db.execute(live._processing_summary(9)).one() == (0, 0, None)


@pytest.mark.asyncio
async def test_failed_live_event_publish_releases_client(monkeypatch):
    client = AsyncMock()
    client.__aenter__.return_value = client
    client.publish.side_effect = ConnectionError()
    monkeypatch.setattr("redis.asyncio.from_url", Mock(return_value=client))
    payload = {"article_id": 1}
    await publish_live_event("processing_completed", 2, payload)
    client.__aexit__.assert_awaited_once()
    assert payload == {"article_id": 1}


@pytest.mark.asyncio
async def test_failed_live_stream_subscription_releases_both_resources(monkeypatch):
    client = MagicMock()
    client.__aenter__.return_value = client
    pubsub = AsyncMock()
    pubsub.__aenter__.return_value = pubsub
    pubsub.subscribe.side_effect = ConnectionError()
    client.pubsub.return_value = pubsub
    monkeypatch.setattr("redis.asyncio.from_url", Mock(return_value=client))
    stream = await live.live_stream()
    with pytest.raises(ConnectionError):
        await anext(stream.body_iterator)
    pubsub.__aexit__.assert_awaited_once()
    client.__aexit__.assert_awaited_once()


@pytest.mark.asyncio
async def test_live_status_uses_article_collected_at(monkeypatch):
    collected_at = datetime.now(timezone.utc)
    db = SimpleNamespace(
        scalar=AsyncMock(
            side_effect=[
                None,
                None,
                collected_at,
                None,
            ]
        )
    )
    monkeypatch.setattr(
        live,
        "get_active_company_profile",
        AsyncMock(return_value=SimpleNamespace(company_id=7)),
    )

    result = await live.get_live_status(db)

    assert result["last_article_inserted_at"] == collected_at.isoformat()
    assert result["status"] == "offline"


def test_request_live_refresh_queues_poll(monkeypatch):
    send_task = Mock(return_value=SimpleNamespace(id="task-123"))
    monkeypatch.setattr(live.celery_app, "send_task", send_task)

    response = TestClient(app).post("/api/v1/live/refresh")

    assert response.status_code == 202
    assert response.json() == {
        "status": "queued",
        "task_id": "task-123",
    }
    send_task.assert_called_once_with(
        "ingestion.live_poll",
        expires=settings.live_ingestion_interval_seconds,
    )


def test_scheduled_live_poll_expires_after_interval():
    schedule = celery_app.conf.beat_schedule["live-news-poll-interval"]

    assert schedule["options"]["expires"] == settings.live_ingestion_interval_seconds
