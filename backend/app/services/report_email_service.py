import asyncio
import logging
import smtplib
import ssl
from email.message import EmailMessage
from typing import Sequence

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.generated_report import GeneratedReport, ReportDelivery
from app.models.report_recipient import ReportRecipient


logger = logging.getLogger(__name__)


def report_email_delivery_configured() -> bool:
    has_auth_setting = bool(
        settings.report_email_smtp_username
        or settings.report_email_smtp_password
    )
    complete_auth = bool(
        settings.report_email_smtp_username
        and settings.report_email_smtp_password
    )
    return bool(
        settings.report_email_smtp_host
        and settings.report_email_from
        and (settings.report_email_starttls or not settings.requires_identity)
        and (not has_auth_setting or complete_auth)
    )


async def send_report_batch_email(
    db: AsyncSession,
    *,
    company_id: int,
    records: Sequence[GeneratedReport],
) -> bool:
    if not report_email_delivery_configured():
        return False

    if any(record.company_id != company_id for record in records):
        raise ValueError("Report attachments must belong to the recipient company.")
    recipients = list(
        (
            await db.execute(
                select(ReportRecipient.email)
                .where(ReportRecipient.company_id == company_id)
                .order_by(ReportRecipient.email)
            )
        ).scalars().all()
    )
    attachments = [
        record for record in records
        if record.status == "success" and record.content and record.filename
    ]
    if not recipients or not attachments:
        return False

    message = EmailMessage()
    message["From"] = settings.report_email_from
    message["To"] = ", ".join(recipients)
    message["Subject"] = f"{len(attachments)} report files for company {company_id}"
    message.set_content("Your requested media intelligence report files are attached.")
    for record in attachments:
        content_type = record.content_type or "application/octet-stream"
        maintype, _, subtype = content_type.partition("/")
        message.add_attachment(
            record.content,
            maintype=maintype or "application",
            subtype=subtype or "octet-stream",
            filename=record.filename,
        )

    batches = {record.batch_id for record in attachments}
    if len(batches) != 1:
        raise ValueError("Attachments must share a report batch.")
    batch_id = batches.pop()
    if batch_id:
        claim = await db.scalar(
            insert(ReportDelivery)
            .values(company_id=company_id, batch_id=batch_id, status="sending", attempts=0)
            .on_conflict_do_nothing()
            .returning(ReportDelivery.batch_id)
        )
        await db.commit()
        if not claim:
            return False

    async def track(status: str, attempt: int) -> None:
        if batch_id:
            await db.execute(
                update(ReportDelivery)
                .where(ReportDelivery.company_id == company_id, ReportDelivery.batch_id == batch_id)
                .values(status=status, attempts=attempt)
            )
            await db.commit()

    def send() -> str:
        client = smtplib.SMTP(
            settings.report_email_smtp_host,
            settings.report_email_smtp_port,
            timeout=settings.report_email_timeout_seconds,
        )
        try:
            if settings.report_email_starttls:
                client.starttls(context=ssl.create_default_context())
            if settings.report_email_smtp_username and settings.report_email_smtp_password:
                client.login(
                    settings.report_email_smtp_username,
                    settings.report_email_smtp_password,
                )
            refused = client.send_message(message)
            return "partial" if refused else "accepted"
        finally:
            # A failed QUIT after DATA acceptance must never cause a resend.
            client.close()

    for attempt in range(1, 4):
        await track("sending", attempt)
        try:
            status = await asyncio.to_thread(send)
        except smtplib.SMTPRecipientsRefused as exc:
            temporary = all(400 <= code < 500 for code, _ in exc.recipients.values())
        except smtplib.SMTPResponseException as exc:
            temporary = 400 <= exc.smtp_code < 500
        except ConnectionRefusedError:
            temporary = True
        except Exception:
            # The relay may already have accepted DATA before disconnecting.
            await track("unknown", attempt)
            raise
        else:
            await track(status, attempt)
            logger.info("Report batch SMTP status %s for company %s", status, company_id)
            return status == "accepted"

        if not temporary or attempt == 3:
            await track("exhausted" if temporary else "rejected", attempt)
            logger.warning("Report batch SMTP failure for company %s after %s attempt(s)", company_id, attempt)
            return False
        await asyncio.sleep(2 ** (attempt - 1))
    return False
