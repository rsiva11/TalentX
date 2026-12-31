"""Verify request/response identity and state before publishing a handoff."""
from app.guardrails.agents.agent_budget_guard import (
    AgentGuardrailViolation, MAX_RESULT_BYTES, validate_state,
)
from app.guardrails.agents.agent_memory_guard import reject_credential_fields


def validate_payload(payload):
    validate_state(payload)
    reject_credential_fields(payload)


def validate_handoff(agent, correlation_id, result):
    if result.agent != agent or result.correlation_id != correlation_id:
        raise AgentGuardrailViolation("AGENT_HANDOFF_IDENTITY")
    if result.status != "completed" or result.error_code is not None:
        raise AgentGuardrailViolation("AGENT_HANDOFF_STATUS")
    validate_state(result.output, max_bytes=MAX_RESULT_BYTES)
    reject_credential_fields(result.output)
