from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import live
from app.core.celery_app import celery_app
from app.core.config import settings
from app.main import app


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
