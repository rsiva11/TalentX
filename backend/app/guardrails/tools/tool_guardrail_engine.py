"""Shared client/server admission; authorization remains in domain services."""
from app.guardrails.tools.tool_argument_guard import validate_arguments


def admit_email_call(settings, name, arguments):
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        raise RuntimeError("Email tools disabled")
    return validate_arguments(name, arguments)
