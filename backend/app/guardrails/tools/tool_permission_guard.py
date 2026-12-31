"""Deny-by-default capability groups for trusted internal call sites."""
from enum import StrEnum
from app.observability.guardrail_metrics import SecurityEvent, record_security_event

from app.guardrails.tools.tool_allowlist import EMAIL_TOOLS, EMAIL_QUERY_TOOLS, SUBMISSION_TOOLS


class ToolOrigin(StrEnum):
    ACCOUNT_SERVICE = "account_service"
    INTERVIEW_SERVICE = "interview_service"
    OUTBOX_WORKER = "outbox_worker"
    HUMAN_QUERY = "human_query"


_ALLOWED = {
    ToolOrigin.ACCOUNT_SERVICE: EMAIL_TOOLS - SUBMISSION_TOOLS - {"send_interview_invitation"},
    ToolOrigin.INTERVIEW_SERVICE: frozenset({"send_interview_invitation"}),
    ToolOrigin.OUTBOX_WORKER: SUBMISSION_TOOLS,
    ToolOrigin.HUMAN_QUERY: EMAIL_QUERY_TOOLS,
}


def require_tool_permission(origin, name):
    if not isinstance(origin, ToolOrigin) or not isinstance(name, str) or name not in _ALLOWED[origin]:
        record_security_event(SecurityEvent.TOOL_PERMISSION_DENIED)
        raise PermissionError("MCP_TOOL_PERMISSION_DENIED")
