"""MCP-only email delivery via locally isolated stdio tool server.""" 
import sys
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableException


async def _send_with_mcp(tool: str, arguments: dict) -> None:
    settings = get_settings()
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        raise ServiceUnavailableException("Email verification is not configured")
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "app.mcp.servers.email_server"],
    )
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(
                    tool, arguments=arguments,
                    read_timeout_seconds=timedelta(seconds=settings.mcp_tool_timeout_seconds),
                )
                if result.isError or not any(
                    getattr(item, "text", None) == "sent" for item in result.content
                ):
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
    scheduled_at: str, meeting_url: str, expires_at: str,
) -> None:
    """Send recruitment interview details via configured MCP email service."""
    await _send_with_mcp("send_interview_invitation", {
        "email": email, "organization_name": organization_name,
        "job_title": job_title, "scheduled_at": scheduled_at,
        "meeting_url": meeting_url, "expires_at": expires_at,
    })
