"""MCP-only email delivery; no direct SMTP in application request handlers."""
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.core.config import get_settings
from app.core.exceptions import ServiceUnavailableException


async def send_candidate_otp(email: str, code: str) -> None:
    """Run a local stdio MCP server for isolated email delivery."""
    settings = get_settings()
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        raise ServiceUnavailableException("Email verification is not configured")
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp.servers.email_server"],
    )
    try:
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(
                    "send_candidate_verification_code",
                    arguments={"email": email, "otp": code},
                    read_timeout_seconds=__import__("datetime").timedelta(
                        seconds=settings.mcp_tool_timeout_seconds
                    ),
                )
                if result.isError or not any(
                    getattr(item, "text", None) == "sent" for item in result.content
                ):
                    raise RuntimeError("MCP email delivery was not confirmed")
    except Exception:
        raise ServiceUnavailableException("Verification email could not be delivered") from None
