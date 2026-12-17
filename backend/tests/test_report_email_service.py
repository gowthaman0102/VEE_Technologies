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
        company_id=1, batch_id=None, status="success", content=b"test", filename="report.csv", content_type="text/csv",
    )
    smtp.return_value.send_message.return_value = {}
    assert await service.send_report_batch_email(db, company_id=1, records=[report])
    client = smtp.return_value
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


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["partial", "ambiguous", "permanent", "temporary"])
async def test_report_retries_only_definite_transient_failures(monkeypatch, failure):
    monkeypatch.setattr(service, "report_email_delivery_configured", lambda: True)
    monkeypatch.setattr(service.settings, "report_email_from", "sender@example.invalid")
    monkeypatch.setattr(service.settings, "report_email_smtp_username", None)
    monkeypatch.setattr(service.settings, "report_email_starttls", False)
    monkeypatch.setattr(service.asyncio, "sleep", AsyncMock())
    smtp = MagicMock()
    monkeypatch.setattr(service.smtplib, "SMTP", smtp)
    send = smtp.return_value.send_message
    send.side_effect = {
        "partial": [{"b@example.invalid": (450, b"retry")}],
        "ambiguous": [service.smtplib.SMTPServerDisconnected()],
        "permanent": [service.smtplib.SMTPDataError(550, b"no")],
        "temporary": [service.smtplib.SMTPDataError(451, b"busy"), {}],
    }[failure]
    result = MagicMock()
    result.scalars.return_value.all.return_value = ["a@example.invalid", "b@example.invalid"]
    db = SimpleNamespace(execute=AsyncMock(return_value=result))
    row = SimpleNamespace(company_id=1, batch_id=None, status="success", content=b"test",
                          filename="report.csv", content_type="text/csv")
    delivery = service.send_report_batch_email(db, company_id=1, records=[row])
    if failure == "ambiguous":
        with pytest.raises(service.smtplib.SMTPServerDisconnected):
            await delivery
    else:
        assert await delivery == (failure == "temporary")
    assert send.call_count == (2 if failure == "temporary" else 1)
    assert smtp.return_value.close.call_count == send.call_count


def test_protected_mail_requires_tls(monkeypatch):
    monkeypatch.setattr(service.settings, "app_env", "production")
    monkeypatch.setattr(service.settings, "report_email_from", "sender@example.invalid")
    monkeypatch.setattr(service.settings, "report_email_smtp_host", "smtp.example.invalid")
    monkeypatch.setattr(service.settings, "report_email_smtp_username", None)
    monkeypatch.setattr(service.settings, "report_email_smtp_password", None)
    monkeypatch.setattr(service.settings, "report_email_starttls", False)
    assert not service.report_email_delivery_configured()
    monkeypatch.setattr(service.settings, "report_email_starttls", True)
    assert service.report_email_delivery_configured()
