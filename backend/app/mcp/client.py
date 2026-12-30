"""Internal, allowlisted stdio MCP client. No model-controlled tool names."""
import sys
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.core.config import get_settings

EMAIL_TOOLS = frozenset({
    "send_candidate_verification_code", "send_hr_invitation",
    "send_company_admin_invitation", "send_organization_rejection",
    "send_supporter_invitation", "send_password_reset",
    "send_interview_invitation",
})


async def call_email_tool(name: str, arguments: dict) -> str:
    settings = get_settings()
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        raise RuntimeError("Email tools disabled")
    if name not in EMAIL_TOOLS:
        raise ValueError("Email tool not allowed")
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "app.mcp.servers.email_server"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                name, arguments=arguments,
                read_timeout_seconds=timedelta(seconds=settings.mcp_tool_timeout_seconds),
            )
            if result.isError or len(result.content) != 1:
                raise RuntimeError("MCP email submission unconfirmed")
            value = getattr(result.content[0], "text", None)
            if value not in {"sent", "accepted", "retryable", "failed", "unknown"}:
                raise RuntimeError("Unexpected MCP email result")
            return value
