"""Internal, allowlisted stdio MCP client. No model-controlled tool names."""
import asyncio
import os
import sys
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.core.config import Settings, get_settings
from app.guardrails.tools.tool_allowlist import EMAIL_TOOLS, EMAIL_QUERY_TOOLS, require_tool
from app.guardrails.tools.tool_guardrail_engine import admit_email_call
from app.guardrails.tools.tool_result_guard import validate_result
from app.guardrails.tools.tool_timeout_guard import bounded_timeout
from app.guardrails.tools.tool_permission_guard import ToolOrigin, require_tool_permission
from app.mcp.security.tool_guard import PERMIT_ENV, issue_permit

from app.observability.runtime_metrics import record_mcp

async def _call(name: str, arguments: dict, *, origin: ToolOrigin | None):
    settings = get_settings()
    arguments = admit_email_call(settings, name, arguments)
    timeout = bounded_timeout(settings.mcp_tool_timeout_seconds)
    require_tool_permission(origin, name)
    permit = issue_permit(settings, origin, name, arguments, timeout)
    environment = {key: value for key, value in os.environ.items()
                   if key.lower() in Settings.model_fields}
    environment[PERMIT_ENV] = permit
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "app.mcp.servers.email_server"],
        env=environment,
    )
    async with asyncio.timeout(timeout):
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(
                    name, arguments=arguments,
                    read_timeout_seconds=timedelta(seconds=timeout),
                )
                if result.isError or len(result.content) != 1:
                    raise RuntimeError("MCP email submission unconfirmed")
                value = getattr(result.content[0], "text", None)
                if not isinstance(value, str):
                    raise RuntimeError("Unexpected MCP email result")
                return validate_result(name, value, arguments)


async def call_email_tool(name: str, arguments: dict, *, origin: ToolOrigin | None = None) -> str:
    require_tool(name)
    if name not in EMAIL_TOOLS:
        raise ValueError("Email submission tool not allowed")
    try:
        value = await _call(name, arguments, origin=origin)
        if value not in {"sent", "accepted", "retryable", "failed", "unknown"}:
            raise RuntimeError("Unexpected MCP email outcome")
    except Exception:
        record_mcp("submission_exception")
        raise
    record_mcp(value)
    return value


async def call_email_query(name: str, arguments: dict):
    """Internal authorized read-only tool; never supply bearer tokens to a model."""
    require_tool(name)
    if name not in EMAIL_QUERY_TOOLS:
        raise ValueError("Email query tool not allowed")
    try:
        value = await _call(name, arguments, origin=ToolOrigin.HUMAN_QUERY)
    except Exception:
        record_mcp("query_failed")
        raise
    record_mcp("query_completed")
    return value
