"""Exercise due schedules on a private Celery broker with an in-process mail sink."""
import asyncio
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import socket
import time
from email import policy, message_from_bytes
from aiosmtpd.controller import Controller
from sqlalchemy import select

from celery.contrib.testing.worker import start_worker
from celery.beat import Scheduler
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
if (url.host, url.database, url.username) != ("127.0.0.1", "fixture", "release_audit"):
    raise RuntimeError("Requires the disposable report rehearsal cluster")
os.environ.update(OIDC_ISSUER="", CELERY_BROKER_URL="memory://", CELERY_RESULT_BACKEND="cache+memory://",
                  REPORT_EMAIL_SMTP_HOST="127.0.0.1", REPORT_EMAIL_STARTTLS="false", REPORT_EMAIL_FROM="sender@example.invalid",
                  REPORT_EMAIL_SMTP_USERNAME="",REPORT_EMAIL_SMTP_PASSWORD="")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"backend"))
from app.core.celery_app import celery_app
from app.db.celery_session import CeleryAsyncSessionLocal
from app.models.report_recipient import ReportRecipient
from app.models.report_schedule import ReportSchedule
from app.tasks.report_tasks import run_due_report_schedules_task


async def seed():
    async with CeleryAsyncSessionLocal() as db:
        for company in (1, 2):
            db.add(ReportRecipient(company_id=company, email=f"tenant{company}@example.invalid"))
            db.add(ReportSchedule(company_id=company, name="Local delivery test", report_type="custom",
                                  next_run_at=datetime.now(timezone.utc)-timedelta(minutes=1)))
        await db.commit()


assert celery_app.conf.broker_url == "memory://"
assert any(entry["task"] == run_due_report_schedules_task.name for entry in celery_app.conf.beat_schedule.values())
asyncio.run(seed())
from app.models.generated_report import GeneratedReport, ReportDelivery
from app.services.report_email_service import send_report_batch_email, settings


class Capture:
    def __init__(self):
        self.responses = [451, 250, 250]
        self.messages = []

    async def handle_DATA(self, server, session, envelope):
        code = self.responses.pop(0)
        if code == 250:
            self.messages.append((envelope.rcpt_tos, message_from_bytes(envelope.content, policy=policy.default)))
        return f"{code} fixture"


async def verify():
    async with CeleryAsyncSessionLocal() as db:
        deliveries = (await db.scalars(select(ReportDelivery))).all()
        assert sorted((r.status,r.attempts) for r in deliveries) == [("accepted",1),("accepted",2)]
        for company in (1,2):
            records = (await db.scalars(select(GeneratedReport).where(
                GeneratedReport.company_id==company,GeneratedReport.schedule_id.is_not(None)))).all()
            assert len(records)==3
            address = f"tenant{company}@example.invalid"
            message, = [msg for targets,msg in sink.messages if targets==[address]]
            assert str(message["To"])==address and message["Subject"]==f"3 report files for company {company}"
            assert "media intelligence report files" in message.get_body().get_content()
            parts = {part.get_filename():part.get_payload(decode=True) for part in message.iter_attachments()}
            assert {name.split(".")[-1] for name in parts}=={"pdf","xlsx","csv"}
            assert parts=={r.filename:r.content for r in records}
            assert not await send_report_batch_email(db,company_id=company,records=records)
        assert len(sink.messages)==2 and not sink.responses
        from types import SimpleNamespace
        for key,codes,expected in [("permanent",[550],"rejected"),("temporary",[451]*3,"exhausted"),
                                    ("offline",[],"exhausted")]:
            sink.responses = codes.copy()
            if key=="offline":
                controller.stop()
            row=SimpleNamespace(company_id=2,batch_id=key,status="success",content=b"test",filename="test.csv",content_type="text/csv")
            assert not await send_report_batch_email(db,company_id=2,records=[row])
            result=await db.get(ReportDelivery,(2,key))
            assert (result.status,result.attempts)==(expected,len(codes) or 3)
            assert not sink.responses and len(sink.messages)==2


sink = Capture()
with socket.socket() as sock:
    sock.bind(("127.0.0.1",0))
    settings.report_email_smtp_port=sock.getsockname()[1]
assert settings.report_email_smtp_host=="127.0.0.1" and not settings.report_email_starttls
controller = Controller(sink, hostname="127.0.0.1",port=settings.report_email_smtp_port)
controller.start()
with start_worker(celery_app, pool="solo", perform_ping_check=False, concurrency=1):
    start=time.perf_counter()
    class IsolatedBeat(Scheduler):
        def apply_async(self, entry, **kwargs):
            result = super().apply_async(entry, **kwargs)
            jobs.append(result)
            return result

    jobs = []
    scheduler = IsolatedBeat(app=celery_app, lazy=True)
    entry = next(spec for spec in celery_app.conf.beat_schedule.values()
                 if spec["task"] == run_due_report_schedules_task.name)
    scheduler.add(name="fixture", last_run_at=celery_app.now()-timedelta(hours=1), **entry)
    scheduler.tick()
    assert len(jobs)==1
    scheduler.close()
    jobs.extend(run_due_report_schedules_task.delay() for _ in range(4))
    results=[job.get(timeout=60) for job in jobs]
    elapsed=time.perf_counter()-start
    assert [r["count"] for r in results]==[2,0,0,0,0]
asyncio.run(verify())
evidence = {"beat":"isolated due tick","broker":"memory", "worker":"solo","smtp":"loopback aiosmtpd","deliveries":2,
            "attachmentsMatchedPerTenant":3,"batchesPerJob":[r["count"] for r in results],
            "queueDrainSeconds":round(elapsed,3),"duplicateBatchSubmissionsBlocked":2,
            "attempts":{"451ThenAccepted":2,"550":1,"persistent451":3,"connectionRefused":3}}
Path(__file__).with_name("schedule-verification.json").write_text(json.dumps(evidence,indent=2))
