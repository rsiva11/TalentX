"""Local stdio MCP email server; never expose this transport over HTTP."""
from datetime import datetime

from app.mcp.recruitment_queries import query_history, query_status
from urllib.parse import quote, urlparse

from app.mcp.smtp_transport import send_message
from app.mcp.recruitment_submission import submit_approved
from mcp.server.fastmcp import FastMCP

from app.core.config import get_settings
from app.guardrails.tools.tool_guardrail_engine import admit_email_call

mcp = FastMCP("TalentX Email")


async def _send_email(email: str, subject: str, body: str, *, report_outcome: bool = False) -> str:
    settings = get_settings()
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        raise RuntimeError("MCP email is not enabled")
    result = await send_message(settings, email, subject, body)
    if result != "accepted":
        if report_outcome:
            return result
        raise RuntimeError("Email submission was not confirmed")
    return "sent"


@mcp.tool()
async def send_candidate_verification_code(email: str, otp: str) -> str:
    """Deliver a candidate OTP."""
    admit_email_call(get_settings(), "send_candidate_verification_code", {"email": email, "otp": otp})
    settings = get_settings()
    if len(otp) != settings.otp_length or not otp.isascii() or not otp.isdigit():
        raise ValueError("Invalid OTP format")
    return await _send_email(
        email, "TalentX - Verify your candidate email",
        f"Your TalentX verification code is: {otp}\n"
        f"This code expires in {settings.otp_expire_minutes} minutes.\n"
        "Do not share this code. If you did not sign up, ignore this email.\n",
    )


@mcp.tool()
async def send_hr_invitation(email: str, token: str, organization_name: str, expires_hours: int) -> str:
    """Deliver one-time HR activation credentials (token, not password)."""
    admit_email_call(get_settings(), "send_hr_invitation", {"email": email, "token": token, "organization_name": organization_name, "expires_hours": expires_hours})
    if not token or len(token) < 32 or expires_hours != 48:
        raise ValueError("Invalid HR invitation")
    return await _send_email(
        email, "TalentX - HR account invitation",
        f"You have been invited to join {organization_name} as HR on TalentX.\n\n"
        "Open the TalentX HR activation form and enter this one-time invitation token:\n"
        f"{token}\n\n"
        f"This invitation expires in {expires_hours} hours. You will create your own password.\n"
        "If you did not expect this invitation, ignore this email.\n",
    )


@mcp.tool()
async def send_company_admin_invitation(
    email: str, token: str, organization_name: str, expires_hours: int,
) -> str:
    """Email a one-time password-setup link; never email passwords."""
    admit_email_call(get_settings(), "send_company_admin_invitation", {"email": email, "token": token, "organization_name": organization_name, "expires_hours": expires_hours})
    if len(token) < 32 or expires_hours != 48:
        raise ValueError("Invalid admin setup invitation")
    link = get_settings().email_public_base_url.rstrip("/") + "/organization/setup-password?token=" + quote(token, safe="")
    return await _send_email(
        email, "TalentX - Organization approved, set up your admin account",
        f"{organization_name} has been approved on TalentX.\n\n"
        f"Set up your admin password using this one-time link:\n{link}\n\n"
        f"The link expires in {expires_hours} hours. If you did not apply, ignore this email.\n",
    )


@mcp.tool()
async def send_organization_rejection(email: str, organization_name: str, reason: str) -> str:
    """Notify an applicant about a denied organization application."""
    admit_email_call(get_settings(), "send_organization_rejection", {"email": email, "organization_name": organization_name, "reason": reason})
    return await _send_email(
        email, "TalentX - Organization application update",
        f"Your application for {organization_name} was not approved.\n"
        f"Reason: {reason}\nContact TalentX support if you need assistance.\n",
    )


@mcp.tool()
async def send_supporter_invitation(email: str, token: str, expires_hours: int) -> str:
    """Deliver an expiring platform supporter setup token."""
    admit_email_call(get_settings(), "send_supporter_invitation", {"email": email, "token": token, "expires_hours": expires_hours})
    if len(token) < 32 or expires_hours != 48:
        raise ValueError("Invalid invitation")
    link = get_settings().email_public_base_url.rstrip("/") + "/support/setup-password?token=" + quote(token, safe="")
    return await _send_email(
        email, "TalentX - Supporter account invitation",
        "You have been invited by TalentX Admin to handle candidate support queries.\n"
        f"Set your password using this one-time link: {link}\n"
        f"Expires in {expires_hours} hours. Ignore if unexpected.\n",
    )


@mcp.tool()
async def send_password_reset(email: str, token: str, expires_minutes: int) -> str:
    """Deliver an expiring single-use reset link; no credentials are emailed."""
    admit_email_call(get_settings(), "send_password_reset", {"email": email, "token": token, "expires_minutes": expires_minutes})
    if len(token) < 32 or expires_minutes != 30:
        raise ValueError("Invalid password reset request")
    link = get_settings().email_public_base_url.rstrip("/") + "/reset-password?token=" + quote(token, safe="")
    return await _send_email(
        email, "TalentX - Reset your password",
        "A password reset was requested for your TalentX account.\n\n"
        f"Reset your password using this link: {link}\n\n"
        f"The link expires in {expires_minutes} minutes.\n"
        "If you did not request a reset, you can ignore this email.\n",
    )


@mcp.tool()
async def send_interview_invitation(
    email: str, organization_name: str, job_title: str,
    available_at: str, meeting_url: str, expires_at: str,
) -> str:
    """Notify a shortlisted candidate of a one-day recruitment interview window."""
    admit_email_call(get_settings(), "send_interview_invitation", {"email": email, "organization_name": organization_name, "job_title": job_title, "available_at": available_at, "meeting_url": meeting_url, "expires_at": expires_at})

    starts = datetime.fromisoformat(available_at)
    ends = datetime.fromisoformat(expires_at)
    parsed = urlparse(meeting_url)
    if (starts.tzinfo is None or ends.tzinfo is None or
            not (ends > starts and (ends - starts).total_seconds() == 86400) or
            parsed.scheme not in {"https", "http"} or not parsed.netloc):
        raise ValueError("Invalid interview invitation")
    if len(organization_name) > 160 or len(job_title) > 160 or len(meeting_url) > 2048:
        raise ValueError("Interview invitation is too long")
    return await _send_email(
        email, "TalentX - Interview invitation",
        f"{organization_name} has invited you to interview for {job_title}.\n\n"
        f"Interview available from: {available_at}\n"
        f"Interview link: {meeting_url}\n"
        f"Attend before: {expires_at} (24 hours after invitation).\n\n"
        f"Candidate portal: {get_settings().email_public_base_url.rstrip('/')}/candidate/interviews\n"
        "Open TalentX and start your interview at any time before the deadline.\n"
        "No appointment or scheduled start time is required.\n",
        report_outcome=True,
    )


@mcp.tool()
async def submit_approved_recruitment_email(tenant_id: str, email_id: str, lease: str) -> str:
    """Submit one persisted, approved and claimed recruitment communication."""
    admit_email_call(get_settings(), "submit_approved_recruitment_email", {"tenant_id": tenant_id, "email_id": email_id, "lease": lease})
    return await submit_approved(tenant_id, email_id, lease)


@mcp.tool()
async def submit_assessment_invitation(tenant_id: str, email_id: str, lease: str) -> str:
    """Submit an approved assessment invitation, using its one-time worker lease."""
    admit_email_call(get_settings(), "submit_assessment_invitation", {"tenant_id": tenant_id, "email_id": email_id, "lease": lease})
    return await submit_approved(tenant_id, email_id, lease, expected_kind="assessment_invitation")


@mcp.tool()
async def submit_application_status(tenant_id: str, email_id: str, lease: str) -> str:
    """Submit an approved application update."""
    admit_email_call(get_settings(), "submit_application_status", {"tenant_id": tenant_id, "email_id": email_id, "lease": lease})
    return await submit_approved(tenant_id, email_id, lease, expected_kind="application_status")


@mcp.tool()
async def submit_approved_offer_letter(tenant_id: str, email_id: str, lease: str) -> str:
    """Submit exact offer text reviewed by both HR and company administration."""
    admit_email_call(get_settings(), "submit_approved_offer_letter", {"tenant_id": tenant_id, "email_id": email_id, "lease": lease})
    return await submit_approved(tenant_id, email_id, lease, expected_kind="offer_letter")


@mcp.tool()
async def submit_interview_reminder(tenant_id: str, email_id: str, lease: str) -> str:
    """Submit a reminder of an existing HR-approved interview invitation."""
    admit_email_call(get_settings(), "submit_interview_reminder", {"tenant_id": tenant_id, "email_id": email_id, "lease": lease})
    return await submit_approved(tenant_id, email_id, lease, expected_kind="interview_reminder")


@mcp.tool()
async def recruitment_email_status(access_token: str, tenant_id: str, email_id: str) -> str:
    """Read tenant-scoped submission metadata with a valid human access token."""
    admit_email_call(get_settings(), "recruitment_email_status", {"access_token": access_token, "tenant_id": tenant_id, "email_id": email_id})
    return await query_status(access_token, tenant_id, email_id)


@mcp.tool()
async def recruitment_email_history(access_token: str, tenant_id: str, limit: int = 20, offset: int = 0) -> str:
    """Read tenant-scoped email history, excluding recipients and bodies."""
    admit_email_call(get_settings(), "recruitment_email_history", {"access_token": access_token, "tenant_id": tenant_id, "limit": limit, "offset": offset})
    return await query_history(access_token, tenant_id, limit, offset)


if __name__ == "__main__":
    mcp.run(transport="stdio")
