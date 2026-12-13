"""Integration check against local_copy.py only. No external provider calls."""

import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone, date
from pathlib import Path
from sqlalchemy.engine import make_url
from sqlalchemy import text
from unittest.mock import patch, AsyncMock

assert make_url(os.environ["DATABASE_URL"]).database == "review"
sys.path.insert(0, str(Path.cwd()))
from app.db.celery_session import CeleryAsyncSessionLocal
from app.services.ingestion_catchup_service import (
    claim,
    configured,
    reconcile,
    get_coverage_summary,
    get_coverage_report,
    finish,
    recover,
)
from app.ingestion.archive import Page, ProviderFailure
from app.ingestion.sources import NewsSource
from app.ingestion.types import CollectedArticle
from app.services.article_service import save_collected_article
from app.core.config import settings


async def check():
    now = datetime(2026, 12, 12, 12, tzinfo=timezone.utc)
    async with CeleryAsyncSessionLocal() as db:
        cid = await db.scalar(text("SELECT id FROM companies WHERE name='OpenAI' AND is_active"))
        # Production claims can advance past the fixture clock. Reset scheduling only on this restore.
        assert make_url(os.environ["DATABASE_URL"]).username == "review"
        await db.execute(text("DELETE FROM ingestion_days WHERE company_id=:cid"), dict(cid=cid))
        await db.execute(text("DELETE FROM ingestion_checkpoints WHERE company_id=:cid"), dict(cid=cid))
        before = await db.scalar(text("SELECT count(*) FROM articles"))
        settings.monitoring_starts[cid] = "2026-09-17"
        sources = await configured(db, cid)
        assert await reconcile(db, cid, sources, now)
        assert await reconcile(db, cid, sources, now)
        data = await get_coverage_summary(db, company_id=cid, now=now, details=True)
        assert data["windows_done"] == 0
        print("initial", data["windows_total"], len(data["ledger"]), flush=True)
        report = await get_coverage_report(db, company_id=cid, days=73, now=now)
        assert len(report["coverage"]) == 73
        source = next(x for x in sources if x.key == "google_news_company")
        row = await claim(db, cid, source, now)
        assert row.target == now and row.day == now.date()
        async with CeleryAsyncSessionLocal() as restarted:
            assert not await claim(restarted, cid, source, now)
            renewed = await claim(restarted, cid, source, now + timedelta(minutes=16))
            assert renewed.day == row.day and renewed.token != row.token
            assert await finish(db, row, now, failure=ProviderFailure("expired")) == "stale"
            assert (
                await recover(restarted, cid, source, renewed, AsyncMock(return_value=Page([])))
                == "partial"
            )
        row = await claim(db, cid, source, now)
        assert row.day == date(2026, 12, 11)
        assert (
            await recover(db, cid, source, row, AsyncMock(return_value=Page([])))
            == "complete_no_results"
        )
        row = await claim(db, cid, source, now)
        assert row.day < date(2026, 11, 1)
        assert (
            await finish(db, row, now, failure=ProviderFailure("rate_limited", 7200)) == "retry_pending"
        )
        assert not await claim(db, cid, source, now + timedelta(minutes=30))
        data = await get_coverage_summary(db, company_id=cid, now=now)
        assert data["contiguous_date"] is None and data["retrying"] == 1
        tenant = await db.scalar(text("INSERT INTO clients(name) VALUES ('Review') RETURNING id"))
        other = await db.scalar(
            text("INSERT INTO companies(name,client_id) VALUES ('Fixture',:t) RETURNING id"),
            {"t": tenant},
        )
        settings.monitoring_starts[other] = "2026-11-01"
        await reconcile(db, other, [source], now)
        item = CollectedArticle(
            source_name="Fixture",
            source_type="rss",
            external_id="same",
            title="Fixture",
            url="https://example.invalid/review",
            published_at=now - timedelta(days=1),
        )
        one, created = await save_collected_article(db, item, company_id=cid)
        assert created
        two, created = await save_collected_article(db, item, company_id=other, recovery_day=row.day)
        assert created and two.id != one.id
        assert not (await save_collected_article(db, item, company_id=other))[1]
        assert (
            await db.scalar(
                text("SELECT count(*) FROM recovery_processing WHERE company_id=:id"), {"id": other}
            )
            == 1
        )
        # Persist a continuation across a worker/session boundary, then retry a timeout.
        r = await claim(db, other, source, now, requested_day=date(2026, 11, 3))
        assert (
            await recover(db, other, source, r, AsyncMock(return_value=Page([], {"page": 2})))
            == "partial"
        )
        after = datetime.now(timezone.utc) + timedelta(minutes=1)
        async with CeleryAsyncSessionLocal() as fresh:
            nxt = await claim(fresh, other, source, after, requested_day=r.day)
            assert nxt.cursor["page"] == 2
            assert (
                await recover(fresh, other, source, nxt, AsyncMock(side_effect=TimeoutError()))
                == "retry_pending"
            )
            assert not await claim(fresh, other, source, after, requested_day=r.day)
            nxt = await claim(fresh, other, source, after + timedelta(hours=1), requested_day=r.day)
            assert nxt.cursor["page"] == 2
            assert (
                await recover(fresh, other, source, nxt, AsyncMock(return_value=Page([])))
                == "complete_no_results"
            )
        for _ in range(41):
            row = await claim(db, other, source, now)
            assert row
            await recover(db, other, source, row, AsyncMock(return_value=Page([])))
        with patch(
            "app.services.ingestion_catchup_service.configured", AsyncMock(return_value=[source])
        ):
            result = await get_coverage_summary(db, company_id=other, now=now)
            assert result["windows_done"] == 41 and result["contiguous_date"] == "2026-12-11"
            assert result["current_day"] == "partial"
        assert await db.scalar(text("SELECT count(*) FROM articles")) == before + 2
        # Close the open day after five days of inactivity. Recheck recent dates.
        future = now + timedelta(days=5)
        await reconcile(db, other, [source], future)
        for i in range(5):
            gap = now.date() + timedelta(days=i)
            r = await claim(db, other, source, future, requested_day=gap)
            assert r and r.target == r.end_at
            if i == 4:
                # A live insert during historical collection must not change its lease.
                late = item.model_copy(
                    update={
                        "external_id": "late",
                        "url": "https://example.invalid/late",
                        "published_at": r.start_at,
                    }
                )
                assert (await save_collected_article(db, late, company_id=other))[1]
                with patch("app.ingestion.archive.public_url", AsyncMock(return_value=True)), patch(
                    "app.services.pre_ingestion_validation_service.datetime"
                ) as clock:
                    clock.now.return_value = future
                    assert (
                        await recover(db, other, source, r, AsyncMock(return_value=Page([late])))
                        == "complete"
                    )
            else:
                await recover(db, other, source, r, AsyncMock(return_value=Page([])))
        await reconcile(db, other, [source], future + timedelta(days=1))
        r = await claim(db, other, source, future + timedelta(days=1), requested_day=gap)
        assert r and r.day == gap
        late2 = late.model_copy(
            update={"external_id": "new", "canonical_url": None, "url": "https://example.invalid/new"}
        )
        with patch("app.ingestion.archive.public_url", AsyncMock(return_value=True)), patch(
            "app.services.pre_ingestion_validation_service.datetime"
        ) as clock:
            clock.now.return_value = future
            assert (
                await recover(db, other, source, r, AsyncMock(return_value=Page([late, late2])))
                == "complete"
            )
        assert (
            (
                await db.execute(
                    text("""SELECT inserted,duplicates FROM ingestion_days
            WHERE company_id=:cid AND day=:day"""),
                    dict(cid=other, day=gap),
                )
            ).one()
            == (1, 2)
        )
        assert (
            await db.scalar(
                text("SELECT count(*) FROM articles WHERE external_id='late' AND company_id=:cid"),
                {"cid": other},
            )
            == 1
        )
        # Two simultaneous startup messages must publish just one window per source.
        from app.tasks import ingestion_tasks as tasks
        from unittest.mock import MagicMock

        sent = MagicMock()
        fake_client = AsyncMock()
        fake_client.__aenter__.return_value = fake_client
        fake_client.exists.return_value = False
        with patch.object(tasks.celery_app, "send_task", sent), patch.object(
            tasks.redis, "from_url", return_value=fake_client
        ):
            await asyncio.gather(
                tasks._run_catch_up(company_id=cid), tasks._run_catch_up(company_id=cid)
            )
            windows = [
                call for call in sent.call_args_list if call.args[0] == "ingestion.process_window"
            ]
            assert len(windows) == 1, len(windows)
            args = windows[0].kwargs["args"]
            client = AsyncMock()
            client.__aenter__.return_value = client
            client.set.return_value = True

            async def empty_page(db, cid, source, row):
                return await recover(db, cid, source, row, AsyncMock(return_value=Page([])))

            with patch.object(tasks.redis, "from_url", return_value=client), patch.object(
                tasks, "recover", empty_page
            ), patch.object(tasks, "publish_live_event", AsyncMock()):
                completed = await tasks._run_catch_up_window(*args)
                assert completed["status"] in ("partial", "complete_no_results"), completed
                assert (await tasks._run_catch_up_window(*args))["status"] == "stale"
            assert windows[0].kwargs["queue"] == settings.recovery_queue_name
            assert all(
                call.kwargs["args"][-1] == cid
                for call in sent.call_args_list
                if call.args[0] == "processing.process_backfill_article"
            )
        print("PASS replay isolation lost leases interrupted recovery empty days deduplication")


asyncio.run(check())
