"""Run only on the isolated local_copy.py restore. Never contact providers."""

import asyncio, os, sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, patch
from sqlalchemy import select, text
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
assert url.database == "review" and url.username == "review" and url.host == "127.0.0.1"
sys.path.insert(0, str(Path.cwd()))
from app.db.celery_session import CeleryAsyncSessionLocal
from app.models.risk_assessment import RiskAssessment
from app.models.article_triage import ArticleTriage
from app.services.article_service import save_collected_article
from app.ingestion.types import CollectedArticle
from app.api.v1.live import get_live_status
from app.services.dashboard_service import get_dashboard_overview, get_dashboard_risk_analytics
from app.services.risk_rule_service import risk_level_from_score
from app.tasks.processing_tasks import _resume_recovery


def copy_row(row, **values):
    return type(row)(
        **{
            c.name: getattr(row, c.name)
            for c in row.__table__.columns
            if c.name not in ("id", "updated_at", "created_at") and c.name not in values
        },
        **values
    )


async def check():
    async with CeleryAsyncSessionLocal() as db:
        cid = await db.scalar(text("SELECT id FROM companies WHERE name='OpenAI' AND is_active"))
        other = await db.scalar(text("SELECT id FROM companies WHERE id!=:id LIMIT 1"), dict(id=cid))
        assert other

        async def counts(company):
            o = await get_dashboard_overview(db, company)
            a = await get_dashboard_risk_analytics(db, company)
            levels = {x.label: x.count for x in a.risk_levels}
            assert sum(levels.values()) == a.total_assessments
            assert (o.high_risk_items, o.critical_risk_items) == (levels["high"], levels["critical"])
            return levels

        base = await counts(cid)
        foreign = await counts(other)
        template = await db.scalar(select(RiskAssessment).filter_by(company_id=cid).limit(1))
        triage = await db.get(ArticleTriage, template.triage_id)
        when = datetime.now(timezone.utc) - timedelta(days=30)
        item = CollectedArticle(
            source_name="Fixture",
            source_type="rss",
            external_id="risk-only",
            title="Fixture",
            url="https://example.invalid/risk",
            published_at=when,
        )
        article, new = await save_collected_article(db, item, company_id=cid, recovery_day=when.date())
        assert new and article.published_at == when
        assert (await _resume_recovery(article.id, other))["status"] == "stale"
        with patch(
            "app.tasks.processing_tasks.process_article_by_id", AsyncMock(side_effect=TimeoutError())
        ):
            assert await _resume_recovery(article.id, cid) == dict(status="retry", reason="timeout")
            assert (await _resume_recovery(article.id, cid))["status"] == "stale"
        assert await counts(cid) == base
        fresh = copy_row(triage, article_id=article.id)
        db.add(fresh)
        await db.flush()
        risk = copy_row(template, article_id=article.id, triage_id=fresh.id)
        previous = (await get_live_status(db, cid))["risk_version"]
        for score, label in [(39, "low"), (40, "medium"), (60, "high"), (80, "critical"), (70, "high")]:
            risk.risk_level = risk_level_from_score(score)
            assert risk.risk_level == label
            risk.risk_score = score
            db.add(risk)
            await db.commit()
            expected = base.copy()
            expected[label] += 1
            assert await counts(cid) == expected and await counts(other) == foreign
            version = (await get_live_status(db, cid))["risk_version"]
            assert version and previous != version
            previous = version
            assert not (await save_collected_article(db, item, company_id=cid))[1]
            assert await counts(cid) == expected
        print(
            "PASS timeout retry duplicate historical date tenant isolation four levels reclassification live version"
        )


asyncio.run(check())
