"""Reject unexpected results without leaking raw MCP content."""
import json
from app.guardrails.output.schema_guard import unique_object, reject_constant
from app.observability.guardrail_metrics import SecurityEvent, record_security_event

from app.guardrails.tools.tool_allowlist import EMAIL_QUERY_TOOLS, SUBMISSION_TOOLS, require_tool
from app.schemas.recruitment_email_schema import EmailHistory

MAX_RESULT_CHARS = 262144
_FIELDS = frozenset(EmailHistory.model_fields)
_OUTCOMES = frozenset({"sent", "accepted", "retryable", "failed", "unknown"})


def validate_result(name, value, arguments):
    require_tool(name)
    if not isinstance(value, str) or len(value) > MAX_RESULT_CHARS:
        record_security_event(SecurityEvent.TOOL_RESULT_REJECTED)
        raise RuntimeError("MCP_RESULT_UNCONFIRMED")
    if name not in EMAIL_QUERY_TOOLS:
        allowed = (_OUTCOMES - {"sent"}) if name in SUBMISSION_TOOLS else _OUTCOMES
        if value not in allowed:
            record_security_event(SecurityEvent.TOOL_RESULT_REJECTED)
            raise RuntimeError("MCP_RESULT_UNCONFIRMED")
        return value
    try:
        parsed = json.loads(value, object_pairs_hook=unique_object, parse_constant=reject_constant)
        rows = parsed if name == "recruitment_email_history" else [parsed]
        if not isinstance(rows, list) or len(rows) > arguments.get("limit", 1):
            raise ValueError()
        output = []
        for row in rows:
            if not isinstance(row, dict) or not row.keys() <= _FIELDS:
                raise ValueError()
            item = EmailHistory.model_validate(row)
            if item.tenant_id != arguments["tenant_id"].lower():
                raise ValueError()
            if name == "recruitment_email_status" and item.id != arguments["email_id"].lower():
                raise ValueError()
            output.append(item.model_dump(mode="json"))
        if name == "recruitment_email_status":
            return output[0]
        return output
    except (ValueError, TypeError, KeyError, IndexError, RecursionError):
        record_security_event(SecurityEvent.TOOL_RESULT_REJECTED)
        raise RuntimeError("MCP_RESULT_UNCONFIRMED") from None
