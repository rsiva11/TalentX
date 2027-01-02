"""Privacy-safe security event logging; no free-form metadata."""
import json
import logging
from contextvars import ContextVar
from datetime import datetime, timezone
from enum import StrEnum
from uuid import UUID

from app.observability.runtime_metrics import record_guardrail

logger = logging.getLogger("talentx.security")
request_correlation = ContextVar("security_request_correlation", default=None)


class SecurityEvent(StrEnum):
    INPUT_REJECTED = "guardrail.input.rejected"
    OUTPUT_REJECTED = "guardrail.output.rejected"
    AGENT_REJECTED = "guardrail.agent.rejected"
    TOOL_ARGUMENT_REJECTED = "guardrail.tool.argument_rejected"
    TOOL_NOT_ALLOWED = "guardrail.tool.not_allowed"
    TOOL_PERMISSION_DENIED = "guardrail.tool.permission_denied"
    TOOL_RESULT_REJECTED = "guardrail.tool.result_rejected"
    TOOL_PERMIT_REJECTED = "guardrail.tool.permit_rejected"
    FAIRNESS_FLAGGED = "guardrail.fairness.flagged"
    APPROVAL_REJECTED = "guardrail.approval.rejected"
    RETRIEVAL_EXCLUDED = "guardrail.retrieval.excluded"
    AUTH_REJECTED = "security.authentication.rejected"
    ACCESS_DENIED = "security.authorization.denied"
    RATE_LIMITED = "security.rate_limited"


def record_security_event(event: SecurityEvent) -> None:
    """Fixed event names only. Do not accept messages, IDs or raw exceptions."""
    if not isinstance(event, SecurityEvent):
        return
    record_guardrail(event.value)
    payload = {"event": event.value, "timestamp": datetime.now(timezone.utc).isoformat(),
               "outcome": "blocked_or_flagged"}
    correlation = request_correlation.get()
    if isinstance(correlation, UUID):
        payload["request_id"] = correlation.hex
    # Stderr is safe for the stdio MCP protocol; never write to stdout here.
    logger.warning("%s", json.dumps(payload, separators=(",", ":")))
