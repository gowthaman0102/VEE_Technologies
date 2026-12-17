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
        from app.services.client_configuration_service import update_client_config, get_client_config
        from app.schemas.client_configuration import ClientConfigurationUpdate

        old = (await get_client_config(db, cid)).risk.model_dump()
        policy = dict(medium_threshold=40, high_threshold=65, critical_threshold=80)
        if policy == old:
            policy["critical_threshold"] = 85
        updated = await update_client_config(
            db, cid, ClientConfigurationUpdate(risk=policy, expected_version=(await get_client_config(db, cid)).configuration_version), actor="fixture"
        )
        assert updated.risk.model_dump() == policy
        audit = (
            await db.execute(
                text("""select previous_policy,new_policy,actor from risk_policy_audit
            where company_id=:cid order by id desc limit 1"""),
                dict(cid=cid),
            )
        ).one()
        assert tuple(audit) == (old, policy, "fixture")
        assert await counts(cid) == base and await counts(other) == foreign
        assert risk_level_from_score(64, updated.risk) == "medium"
        assert risk_level_from_score(65, updated.risk) == "high"
        assert risk_level_from_score(85, updated.risk) == "critical"
        # Commit failures must not publish the new policy or leave a phantom audit row.
        from sqlalchemy.exc import SQLAlchemyError

        with patch.object(db, "commit", AsyncMock(side_effect=SQLAlchemyError("controlled failure"))):
            try:
                await update_client_config(
                    db,
                    cid,
                    ClientConfigurationUpdate(risk=dict(policy, medium_threshold=41), expected_version=updated.configuration_version),
                    actor="rollback",
                )
            except SQLAlchemyError:
                await db.rollback()
            else:
                raise AssertionError("expected rollback")
        assert (await get_client_config(db, cid)).risk.model_dump() == policy
        assert not await db.scalar(
            text("select count(*) from risk_policy_audit where actor='rollback'")
        )
        print(
            "PASS persisted policy audit rollback prospective classification unchanged historical totals"
        )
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
        from app.services.risk_assessment_service import restore_assessment

        saved = await restore_assessment(db, fresh)
        assert saved.risk.risk_score == 70 and saved.risk.risk_level == "high"
        # A completed article with an interrupted outbox acknowledgement needs no new inference.
        from app.tasks import intelligence_tasks as tasks

        done = await db.scalar(
            text("""select article_id from recovery_processing where company_id=:cid
            and stage='complete' order by article_id limit 1"""),
            dict(cid=cid),
        )
        assert done
        await db.execute(
            text("update recovery_processing set stage='queued',finished=NULL where article_id=:id"),
            dict(id=done),
        )
        await db.commit()
        with patch.object(
            tasks, "triage_article", AsyncMock(side_effect=AssertionError())
        ), patch.object(
            tasks, "generate_risk_insight", AsyncMock(side_effect=AssertionError())
        ), patch.object(
            tasks, "analyze_article_sentiment", AsyncMock(side_effect=AssertionError())
        ), patch.object(
            tasks, "analyze_article_business_impact", AsyncMock(side_effect=AssertionError())
        ):
            assert (await _resume_recovery(done, cid))["status"] == "resumed"
            assert (await _resume_recovery(done, cid))["status"] == "stale"
        print("PASS interrupted acknowledgement resumed without model calls")
        from app.tasks.ingestion_tasks import _dispatch_processing,celery_app
        from app.core.config import settings
        # An expired delivery should not wait behind the entire never-started backlog.
        await db.execute(text("""UPDATE recovery_processing SET stage='pending',
            next_attempt=now()-interval '1 day' WHERE company_id=:cid and finished is null"""),dict(cid=cid))
        interrupted=await db.scalar(text("""SELECT article_id FROM recovery_processing WHERE
            company_id=:cid and archive and finished is null ORDER BY article_id DESC LIMIT 1"""),dict(cid=cid))
        assert interrupted
        await db.execute(text("""UPDATE recovery_processing SET stage='intelligence',
            next_attempt=now()-interval '1 minute' WHERE article_id=:id"""),dict(id=interrupted))
        await db.commit()
        with patch.object(celery_app,"send_task") as send, patch.object(settings,"recovery_dispatch_limit",2):
            await _dispatch_processing(db,cid)
            await _dispatch_processing(db,cid)
            sent=[call.kwargs["args"][0] for call in send.call_args_list]
            assert len(sent)==2 and interrupted in sent
            assert await db.scalar(text("""SELECT count(distinct archive) FROM recovery_processing
                WHERE article_id=ANY(:ids)"""),dict(ids=sent))==2
        print("PASS interrupted delivery priority and bounded fair admission")
        print(
            "PASS timeout retry duplicate historical date tenant isolation four levels reclassification live version"
        )


asyncio.run(check())
