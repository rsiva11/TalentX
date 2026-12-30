"""Private stdio MCP dispatch: accepts only a persisted, HR-approved delivery ID."""
import asyncio
import re
from email.message import EmailMessage
from pathlib import Path
from string import Template

import aiosmtplib
from mcp.server.fastmcp import FastMCP

from app.core.config import get_settings
from app.core.database import connect_db, close_db, get_database
from app.core.exceptions import TalentXException
from app.repositories.email_repository import EmailRepository
from app.schemas.email_schema import EmailKind
from app.services.recruitment_email_service import approval_still_active, evidence

mcp = FastMCP("TalentX approved recruitment email")
TEMPLATES = Path(__file__).resolve().parents[3] / "resources" / "email_templates"
SUBJECTS = {
    EmailKind.ASSESSMENT: "TalentX - Assessment invitation",
    EmailKind.APPLICATION: "TalentX - Application status update",
    EmailKind.OFFER: "TalentX - Approved offer letter",
}


def render(kind, values):
    path = TEMPLATES / (kind.value + ".txt")
    return Template(path.read_text(encoding="utf-8")).substitute(values)


async def smtp_submit(message, settings):
    # Only retry failures known to precede SMTP message submission.
    smtp = aiosmtplib.SMTP(hostname=settings.smtp_host, port=settings.smtp_port,
                           start_tls=True, validate_certs=True, timeout=15)
    try:
        await smtp.connect()
        await smtp.login(settings.smtp_username, settings.smtp_password.get_secret_value())
    except aiosmtplib.errors.SMTPResponseException as exc:
        return ("retry" if 400 <= exc.code < 500 else "failed", "SMTP_PRE_SUBMISSION")
    except (OSError, asyncio.TimeoutError, aiosmtplib.errors.SMTPException):
        return "retry", "SMTP_CONNECTION"
    else:
        try:
            refused, _ = await smtp.send_message(message)
            if refused:
                return "failed", "RECIPIENT_REFUSED"
            return "accepted", "SMTP_ACCEPTED"
        except Exception:
            # DATA may have been accepted before the response was lost.
            return "unknown", "SMTP_SUBMISSION_UNCERTAIN"
    finally:
        smtp.close()


async def dispatch(db, delivery_id, settings):
    repo = EmailRepository(db)
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        return "disabled"
    doc = await repo.claim(delivery_id)
    if not doc:
        return "not_due"
    try:
        if not await approval_still_active(db, doc):
            return await repo.finish(doc, "cancelled", "APPROVAL_REVOKED")
        kind = EmailKind(doc["kind"])
        app, candidate, org, revision = await evidence(
            db, doc["tenant_id"], doc["application_id"], kind, doc["resource_id"],
        )
        if revision != doc["revision"] or app["candidate_id"] != doc["candidate_id"]:
            return await repo.finish(doc, "cancelled", "EVIDENCE_CHANGED")
        values = {"organization": org["name"], "job": app["job_title"],
                  "status": app["status"].replace("_", " "), "letter": ""}
        if kind == EmailKind.OFFER:
            offer = await repo.offers.find_one({"_id": doc["resource_id"], "tenant_id": doc["tenant_id"]})
            values["letter"] = offer["letter"]
        message = EmailMessage()
        message["From"] = settings.smtp_from_email
        message["To"] = candidate["email"]
        message["Subject"] = SUBJECTS[kind]
        message["Message-ID"] = "<" + delivery_id + "@talentx.invalid>"
        message.set_content(render(kind, values))
    except TalentXException:
        return await repo.finish(doc, "cancelled", "EVIDENCE_INVALID")
    except Exception:
        return await repo.finish(doc, "retry", "PRE_SUBMISSION_ERROR")
    status, code = await smtp_submit(message, settings)
    return await repo.finish(doc, status, code)


@mcp.tool()
async def dispatch_approved_email(delivery_id: str) -> str:
    """Process a due approved record, without accepting a recipient or message body."""
    if not re.fullmatch(r"[a-f0-9]{64}", delivery_id):
        raise ValueError("Invalid delivery identifier")
    await connect_db()
    try:
        return await dispatch(get_database(), delivery_id, get_settings())
    finally:
        await close_db()


if __name__ == "__main__":
    mcp.run(transport="stdio")
