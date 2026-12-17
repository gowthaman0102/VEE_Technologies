"""Read only aggregate timing, calendar and pipeline metrics from the local review installation."""

import sys, asyncio, json
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.engine import make_url

out = Path(__file__).resolve().parent
sys.path.insert(0, str(out.parents[1] / "backend"))
from app.core.config import settings
from app.db.celery_session import CeleryAsyncSessionLocal
from redis.asyncio import Redis


async def measure():
    assert make_url(settings.database_url).host in ("localhost", "127.0.0.1")
    data = {}
    async with CeleryAsyncSessionLocal() as db:
        cid = await db.scalar(text("select id from companies where name='OpenAI' and is_active"))
        assert cid

        async def rows(key, stmt):
            data[key] = [dict(row) for row in (await db.execute(text(stmt), dict(cid=cid))).mappings()]

        await rows(
            "distribution",
            """select risk_level,risk_score,count(*) n,
        min(created_at)::date first_date,max(created_at)::date last_date
        from risk_assessments where company_id=:cid group by 1,2 order by 1,2""",
        )
        await rows(
            "policy", "select risk, updated_at from company_configurations where company_id=:cid"
        )
        await rows(
            "stages",
            """select p.archive,p.stage,p.failure,a.extraction_status,
            a.embedding is not null embedded, t.id is not null triaged,r.id is not null assessed,
            i.id is not null insight,count(*) n
            from recovery_processing p join articles a on a.id=p.article_id and a.company_id=p.company_id
            left join article_triages t on t.article_id=p.article_id and t.company_id=p.company_id
            left join risk_assessments r on r.article_id=p.article_id and r.company_id=p.company_id
            left join risk_insights i on i.article_id=p.article_id and i.company_id=p.company_id
            where p.company_id=:cid group by 1,2,3,4,5,6,7,8 order by 1,2""",
        )
        await rows(
            "versioned",
            """select risk_level,count(*) n,min(risk_score) minimum,max(risk_score) maximum
            from risk_assessments where company_id=:cid and policy_snapshot is not null group by 1""",
        )
        await rows(
            "since_restart",
            """select count(*) n,avg(extract(epoch from finished-started_at))::int mean_seconds,
            avg(extract(epoch from started_at-dispatched_at))::int mean_queue_seconds
            from recovery_processing where company_id=:cid and stage='complete' and started_at>='2026-12-13 18:03:00+00'""",
        )
        await rows(
            "execution",
            """select now() snapshot,count(*) completed,
            avg(extract(epoch from started_at-dispatched_at))::int queue_seconds,
            avg(extract(epoch from finished-started_at))::int compute_seconds from recovery_processing
            where company_id=:cid and stage='complete' and started_at is not null""",
        )
        await rows(
            "calendar",
            """select day,status,reason,requested_count,pages,discovered,inserted,
            requested_at is not null attempted from ingestion_days where company_id=:cid
            and source_key='google_news_company' order by day""",
        )
    import httpx

    async with httpx.AsyncClient(base_url="http://127.0.0.1:8000/api/v1/") as client:
        for route in ["dashboard/overview", "live/status"]:
            result = await client.get(route, params={"company_id": cid})
            result.raise_for_status()
            data[route] = result.json() if route == "dashboard/overview" else result.json()["coverage"]
    label = sys.argv[1]
    if label not in ("before", "after", "restart"):
        raise ValueError("Unknown sample")
    (out / f"policy-{label}.json").write_text(json.dumps(data, indent=2, default=str))
    print(data["dashboard/overview"], data["live/status"], data["stages"])


asyncio.run(measure())
