import ssl
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services import report_email_service as service


@pytest.mark.asyncio
async def test_report_email_verifies_smtp_certificate(monkeypatch):
    monkeypatch.setattr(service.settings, "report_email_smtp_host", "smtp.invalid")
    monkeypatch.setattr(service.settings, "report_email_from", "sender@example.org")
    monkeypatch.setattr(service.settings, "report_email_starttls", True)
    monkeypatch.setattr(service.settings, "report_email_smtp_username", None)
    monkeypatch.setattr(service.settings, "report_email_smtp_password", None)
    smtp = MagicMock()
    monkeypatch.setattr(service.smtplib, "SMTP", smtp)
    result = MagicMock()
    result.scalars.return_value.all.return_value = ["recipient@example.org"]
    db = SimpleNamespace(execute=AsyncMock(return_value=result))
    report = SimpleNamespace(
        company_id=1, status="success", content=b"test", filename="report.csv", content_type="text/csv",
    )
    assert await service.send_report_batch_email(db, company_id=1, records=[report])
    client = smtp.return_value.__enter__.return_value
    context = client.starttls.call_args.kwargs["context"]
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    client.send_message.assert_called_once()


@pytest.mark.asyncio
async def test_foreign_attachment_rejected_before_delivery(monkeypatch):
    monkeypatch.setattr(service, "report_email_delivery_configured", lambda: True)
    db = SimpleNamespace(execute=AsyncMock())
    with pytest.raises(ValueError, match="recipient company"):
        await service.send_report_batch_email(db, company_id=1, records=[SimpleNamespace(company_id=2)])
    db.execute.assert_not_awaited()
