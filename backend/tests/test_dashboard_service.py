from unittest.mock import AsyncMock

import pytest

from app.services.dashboard_service import (
    get_escalation_history,
    get_dashboard_overview,
)


@pytest.mark.asyncio
async def test_history_reads_qualifying_assessments_before_limit_without_insights():
    from sqlalchemy import create_engine

    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        execute = connection.exec_driver_sql
        execute("CREATE TABLE companies (id INTEGER, is_active BOOLEAN)")
        execute("CREATE TABLE articles (id INTEGER, title TEXT)")
        execute("CREATE TABLE risk_assessments (id INTEGER, company_id INTEGER, article_id INTEGER, "
                "risk_level TEXT, escalation_action TEXT, updated_at TEXT)")
        execute("INSERT INTO companies VALUES (1,1),(2,0)")
        execute("INSERT INTO articles VALUES (1,'older'),(2,'newer')")
        execute("INSERT INTO risk_assessments VALUES (1,1,1,'high','review','2026-01-01'),"
                "(2,1,2,'critical','escalate','2026-01-02'),(3,2,1,'critical','escalate','2026-01-03')")
        execute("INSERT INTO risk_assessments VALUES (?,1,1,'medium','monitor',?)",
                [(value, "2026-02-01") for value in range(4, 65)])
        db = AsyncMock()
        db.execute.side_effect = connection.execute
        rows = await get_escalation_history(db)
        assert [row["title"] for row in rows] == ["newer", "older"]


@pytest.mark.asyncio
async def test_dashboard_overview_separates_total_and_processed_articles(monkeypatch):
    db = AsyncMock()
    
    monkeypatch.setattr(
        "app.services.dashboard_service._active_company_source_names",
        AsyncMock(return_value=(1, ["source-a"]))
    )

    db.scalar.side_effect = [
        46,  # total articles
        3,   # processed intelligence
        1,   # total companies
        1,   # high risk
        0,   # critical risk
        1,   # active alerts
        1,   # overdue alerts
    ]

    result = await get_dashboard_overview(db)

    assert result.total_articles == 46
    assert result.processed_articles == 3

    assert db.scalar.await_count == 7

    scalar_calls = db.scalar.await_args_list

    total_articles_sql = " ".join(
        str(scalar_calls[0].args[0]).lower().split()
    )

    processed_articles_sql = " ".join(
        str(scalar_calls[1].args[0]).lower().split()
    )

    assert total_articles_sql != processed_articles_sql
