"""Authenticated STARTTLS SMTP with conservative submission outcomes.

SMTP acceptance is not proof of inbox delivery. Never retry an ambiguous DATA
outcome automatically; a server may already have accepted the message.
"""
from email.headerregistry import Address
from email.message import EmailMessage
from ssl import create_default_context

import aiosmtplib
from email_validator import validate_email


def address(value: str) -> str:
    return validate_email(value, check_deliverability=False).normalized


def build_message(settings, recipient: str, subject: str, body: str,
                  message_id: str | None = None) -> EmailMessage:
    if not subject.strip() or len(subject) > 250 or any(c in subject for c in "\r\n"):
        raise ValueError("Invalid email subject")
    if not body.strip() or len(body) > 20000:
        raise ValueError("Invalid email body")
    msg = EmailMessage()
    msg["From"] = Address(display_name=settings.smtp_from_name,
                          addr_spec=address(settings.smtp_from_email))
    msg["To"] = address(recipient)
    msg["Subject"] = subject
    if message_id:
        msg["Message-ID"] = message_id
    msg.set_content(body)
    return msg


async def send_message(settings, recipient: str, subject: str, body: str,
                       message_id: str | None = None) -> str:
    if not settings.smtp_use_tls or not settings.smtp_password:
        return "failed"
    msg = build_message(settings, recipient, subject, body, message_id)
    smtp = aiosmtplib.SMTP(
        hostname=settings.smtp_host, port=settings.smtp_port,
        start_tls=True, validate_certs=True, tls_context=create_default_context(),
        timeout=20,
    )
    submitting = False
    try:
        await smtp.connect()
        await smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
        submitting = True
        refused, _ = await smtp.send_message(msg)
        return "failed" if refused else "accepted"
    except aiosmtplib.errors.SMTPResponseException as exc:
        # An explicit negative SMTP response means the transaction was refused.
        return "retryable" if 400 <= exc.code < 500 else "failed"
    except (OSError, TimeoutError, aiosmtplib.errors.SMTPException):
        return "unknown" if submitting else "retryable"
    finally:
        # A QUIT failure must never turn an accepted message into a retry.
        smtp.close()
