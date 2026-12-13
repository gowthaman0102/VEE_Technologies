"""Bounded loopback verification. Run only with normal collectors stopped."""

import asyncio
from datetime import datetime, timezone, date
import sys
from pathlib import Path
from sqlalchemy import text
from sqlalchemy.engine import make_url

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.core.config import settings
from app.db.celery_session import CeleryAsyncSessionLocal
from app.services.ingestion_catchup_service import configured, reconcile, claim, recover


async def run():
    if make_url(settings.database_url).host not in ("127.0.0.1", "localhost"):
        raise RuntimeError("Loopback required")
    async with CeleryAsyncSessionLocal() as db:
        cid = (
            await db.execute(text("SELECT id FROM companies WHERE name='OpenAI' AND is_active"))
        ).scalar_one()
        sources = await configured(db, cid)
        source = next(s for s in sources if s.key == "google_news_company")
        now = datetime.now(timezone.utc)
        if not await reconcile(db, cid, sources, now):
            return
        if await db.scalar(
            text("""SELECT count(*) FROM ingestion_days WHERE company_id=:cid
                AND source_key=:key AND reason='rate_limited' AND retry_at>now()"""),
            dict(cid=cid, key=source.key),
        ):
            return
        for raw in sys.argv[1:]:
            row = await claim(
                db, cid, source, datetime.now(timezone.utc), requested_day=date.fromisoformat(raw)
            )
            if not row:
                continue
            status = await recover(db, cid, source, row)
            counts = (
                await db.execute(
                    text("""SELECT discovered,inserted,duplicates,rejected,reason FROM ingestion_days
                WHERE company_id=:cid AND source_key=:key AND day=:day"""),
                    dict(cid=cid, key=source.key, day=row.day),
                )
            ).one()
            await db.commit()
            print(row.day, status, tuple(counts), flush=True)
            if status != "partial":
                break
            await asyncio.sleep(30)


asyncio.run(run())
