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
            "days",
            """select now() as snapshot, sum(requested_count) requests, sum(pages) pages,
            array_agg(day order by day) filter(where requested_at is not null) dates,
            sum(discovered) found, sum(inserted) stored, sum(duplicates) duplicates,sum(rejected) rejected,
            (select count(*) from pg_stat_activity where datname=current_database()) connections
            from ingestion_days where company_id=:cid and source_key='google_news_company'""",
        )
        await rows(
            "risk",
            """select risk_level,count(*) total,count(*) filter(where id>995) incremental,
          max(risk_score) filter(where id>995) recent_max from risk_assessments where company_id=:cid group by 1""",
        )
        await rows(
            "work",
            """select archive,stage,failure,count(*) n from recovery_processing
            where company_id=:cid group by 1,2,3 order by 1,2""",
        )
        await rows(
            "timing",
            """select count(*) n, avg(extract(epoch from started_at-dispatched_at))::int wait_sec,
            avg(extract(epoch from finished-started_at))::int execution_sec,
            max(extract(epoch from finished-started_at))::int longest_sec from recovery_processing
            where company_id=:cid and started_at is not null and stage='complete'""",
        )
        await rows(
            "extraction",
            """select extraction_status,count(*) n,count(embedding) embedded from articles
            where company_id=:cid group by 1""",
        )
    async with Redis.from_url(settings.celery_broker_url) as client:
        for name in [
            settings.recovery_queue_name,
            settings.backfill_queue_name,
            settings.celery_task_default_queue,
        ]:
            data[name] = sum(
                [
                    await client.llen(name + suffix)
                    for suffix in ["", "\x06\x163", "\x06\x166", "\x06\x169"]
                ]
            )
    (out / "sample.json").write_text(json.dumps(data, indent=2, default=str))
    print(data)


asyncio.run(measure())
