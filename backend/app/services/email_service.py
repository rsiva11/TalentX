"""MCP-only email delivery via locally isolated stdio tool server.""" 
from app.mcp.client import call_email_tool
from app.guardrails.tools.tool_permission_guard import ToolOrigin
from app.core.exceptions import ServiceUnavailableException
from app.core.config import get_settings


class EmailSubmissionUnknown(ServiceUnavailableException):
    """An email may already have been accepted; do not automatically resend."""

    def __init__(self):
        super().__init__("Email submission is unconfirmed; recruiter review required")


async def _send_with_mcp(tool: str, arguments: dict) -> None:
    try:
        result = await call_email_tool(tool, arguments, origin=ToolOrigin.ACCOUNT_SERVICE)
        if result != "sent":
            raise RuntimeError("MCP email delivery was not confirmed")
    except Exception:
        raise ServiceUnavailableException("Email could not be delivered") from None


async def send_candidate_otp(email: str, code: str) -> None:
    await _send_with_mcp(
        "send_candidate_verification_code",
        {"email": email, "otp": code},
    )


async def send_hr_invitation(
    email: str, token: str, *, organization_name: str, expires_hours: int,
) -> None:
    await _send_with_mcp(
        "send_hr_invitation",
        {"email": email, "token": token,
         "organization_name": organization_name, "expires_hours": expires_hours},
    )


async def send_company_admin_invitation(
    email: str, token: str, *, organization_name: str, expires_hours: int,
) -> None:
    await _send_with_mcp(
        "send_company_admin_invitation",
        {"email": email, "token": token, "organization_name": organization_name,
         "expires_hours": expires_hours},
    )


async def send_organization_rejection(
    email: str, *, organization_name: str, reason: str,
) -> None:
    await _send_with_mcp(
        "send_organization_rejection",
        {"email": email, "organization_name": organization_name, "reason": reason},
    )


async def send_supporter_invitation(email: str, token: str, *, expires_hours: int) -> None:
    await _send_with_mcp(
        "send_supporter_invitation",
        {"email": email, "token": token, "expires_hours": expires_hours},
    )


async def send_password_reset(email: str, token: str, *, expires_minutes: int) -> None:
    await _send_with_mcp(
        "send_password_reset", {"email": email, "token": token,
                                "expires_minutes": expires_minutes},
    )


async def send_interview_invitation(
    email: str, *, organization_name: str, job_title: str,
    available_at: str, meeting_url: str, expires_at: str,
) -> None:
    """Send recruitment interview details via configured MCP email service."""
    settings = get_settings()
    if not (settings.mcp_enabled and settings.mcp_email_enabled):
        raise ServiceUnavailableException("Email tools disabled")
    try:
        outcome = await call_email_tool("send_interview_invitation", {
            "email": email, "organization_name": organization_name,
            "job_title": job_title, "available_at": available_at,
            "meeting_url": meeting_url, "expires_at": expires_at,
        }, origin=ToolOrigin.INTERVIEW_SERVICE)
    except Exception:
        raise EmailSubmissionUnknown() from None
    if outcome in {"failed", "retryable"}:
        raise ServiceUnavailableException("Interview email was not accepted")
    if outcome != "sent":
        raise EmailSubmissionUnknown()
