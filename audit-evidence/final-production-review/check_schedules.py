"""Exercise due schedules on a private Celery broker with an in-process mail sink."""
import asyncio
import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from unittest.mock import patch

from celery.contrib.testing.worker import start_worker
from sqlalchemy.engine import make_url

url = make_url(os.environ["DATABASE_URL"])
if (url.host, url.database, url.username) != ("127.0.0.1", "fixture", "release_audit"):
    raise RuntimeError("Requires the disposable report rehearsal cluster")
os.environ.update(CELERY_BROKER_URL="memory://", CELERY_RESULT_BACKEND="cache+memory://",
                  REPORT_EMAIL_SMTP_HOST="fixture.invalid", REPORT_EMAIL_FROM="sender@example.invalid",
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
with patch("app.services.report_email_service.smtplib.SMTP") as smtp:
    sink = smtp.return_value.__enter__.return_value
    sink.send_message.return_value = {}
    with start_worker(celery_app, pool="solo", perform_ping_check=False, concurrency=1):
        first = run_due_report_schedules_task.delay().get(timeout=45)
        second = run_due_report_schedules_task.delay().get(timeout=45)
    assert first["count"] == 2 and second["count"] == 0, (first["count"],second["count"])
    assert sink.send_message.call_count == 2, sink.send_message.call_count
    for company in (1,2):
        message, = [call.args[0] for call in sink.send_message.call_args_list
                    if str(call.args[0]["To"]) == f"tenant{company}@example.invalid"]
        attachments = list(message.iter_attachments())
        assert {part.get_filename().split(".")[-1] for part in attachments} == {"pdf","xlsx","csv"}
        assert all(part.get_filename().startswith(f"company-{company}-") and part.get_payload(decode=True)
                   for part in attachments)
    evidence = {"broker":"memory", "worker":"solo","smtp":"in-process mock","deliveries":2,
                "attachmentsPerTenant":3,"additionalBatchesOnRepeat":second["count"]}
    Path(__file__).with_name("schedule-verification.json").write_text(json.dumps(evidence,indent=2))
