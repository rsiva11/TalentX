"""Local stdio MCP email server; never expose this transport over HTTP."""
from email.message import EmailMessage

import aiosmtplib
from mcp.server.fastmcp import FastMCP

from app.core.config import get_settings

mcp = FastMCP("TalentX Email")


async def _send_email(email: str, subject: str, body: str) -> str:
    settings = get_settings()
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        raise RuntimeError("MCP email is not enabled")
    password = settings.smtp_password.get_secret_value() if settings.smtp_password else ""
    if not all((settings.smtp_username, password, settings.smtp_from_email)):
        raise RuntimeError("SMTP email credentials are not configured")
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = settings.smtp_from_email
    message["To"] = email
    message.set_content(body)
    smtp = aiosmtplib.SMTP(
        hostname=settings.smtp_host, port=settings.smtp_port,
        start_tls=settings.smtp_use_tls, timeout=20,
    )
    async with smtp:
        await smtp.login(settings.smtp_username, password)
        await smtp.send_message(message)
    return "sent"


@mcp.tool()
async def send_candidate_verification_code(email: str, otp: str) -> str:
    """Deliver a candidate OTP."""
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
    if len(token) < 32 or expires_hours != 48:
        raise ValueError("Invalid admin setup invitation")
    from urllib.parse import quote
    # Development URL; frontend route must be implemented separately.
    link = "http://localhost:5173/organization/setup-password?token=" + quote(token, safe="")
    return await _send_email(
        email, "TalentX - Organization approved, set up your admin account",
        f"{organization_name} has been approved on TalentX.\n\n"
        f"Set up your admin password using this one-time link:\n{link}\n\n"
        f"The link expires in {expires_hours} hours. If you did not apply, ignore this email.\n",
    )


@mcp.tool()
async def send_organization_rejection(email: str, organization_name: str, reason: str) -> str:
    """Notify an applicant about a denied organization application."""
    return await _send_email(
        email, "TalentX - Organization application update",
        f"Your application for {organization_name} was not approved.\n"
        f"Reason: {reason}\nContact TalentX support if you need assistance.\n",
    )


@mcp.tool()
async def send_supporter_invitation(email: str, token: str, expires_hours: int) -> str:
    """Deliver an expiring platform supporter setup token."""
    if len(token) < 32 or expires_hours != 48:
        raise ValueError("Invalid invitation")
    from urllib.parse import quote
    link = "http://localhost:5173/support/setup-password?token=" + quote(token, safe="")
    return await _send_email(
        email, "TalentX - Supporter account invitation",
        "You have been invited by TalentX Admin to handle candidate support queries.\n"
        f"Set your password using this one-time link: {link}\n"
        f"Expires in {expires_hours} hours. Ignore if unexpected.\n",
    )


@mcp.tool()
async def send_password_reset(email: str, token: str, expires_minutes: int) -> str:
    """Deliver an expiring single-use reset link; no credentials are emailed."""
    if len(token) < 32 or expires_minutes != 30:
        raise ValueError("Invalid password reset request")
    from urllib.parse import quote
    link = "http://localhost:5173/reset-password?token=" + quote(token, safe="")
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
    scheduled_at: str, meeting_url: str, expires_at: str,
) -> str:
    """Notify a shortlisted candidate of a one-day recruitment interview window."""
    from datetime import datetime
    from urllib.parse import urlparse

    starts = datetime.fromisoformat(scheduled_at)
    ends = datetime.fromisoformat(expires_at)
    parsed = urlparse(meeting_url)
    if (starts.tzinfo is None or ends.tzinfo is None or
            parsed.scheme not in {"https", "http"} or not parsed.netloc):
        raise ValueError("Invalid interview invitation")
    if len(organization_name) > 160 or len(job_title) > 160 or len(meeting_url) > 2048:
        raise ValueError("Interview invitation is too long")
    return await _send_email(
        email, "TalentX - Interview invitation",
        f"{organization_name} has invited you to interview for {job_title}.\n\n"
        f"Scheduled start: {scheduled_at}\n"
        f"Interview link: {meeting_url}\n"
        f"Attend before: {expires_at} (24 hours after invitation).\n\n"
<<<<<<< HEAD
        "Candidate portal: http://localhost:5173/candidate/interviews\n"
=======
        "Candidate portal: http://localhost:5173/candidate/interviews\n"     
>>>>>>> 6eacfce (fix errors)
        "Open TalentX, view your interview, and check in when your interview starts.\n"
        "If you need an alternative slot, contact the recruiter before the deadline.\n",
    )


if __name__ == "__main__":
    mcp.run(transport="stdio")
