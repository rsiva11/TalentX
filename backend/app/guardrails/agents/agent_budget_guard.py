"""Bound JSON-compatible agent state before dispatch and handoff."""
import json
import math
from app.observability.guardrail_metrics import SecurityEvent, record_security_event

MAX_PAYLOAD_BYTES = 64 * 1024
MAX_RESULT_BYTES = 256 * 1024
MAX_DEPTH = 16
MAX_NODES = 12000


class AgentGuardrailViolation(ValueError):
    """Fixed reason only; never include private state."""

    def __init__(self, *args):
        record_security_event(SecurityEvent.AGENT_REJECTED)
        super().__init__(*args)


def validate_state(value, *, max_bytes=MAX_PAYLOAD_BYTES):
    # Charge a conservative UTF-8 JSON byte budget without first serializing
    # an arbitrarily large or cyclic object.
    stack = [(value, 0)]
    nodes = used = 0
    while stack:
        item, depth = stack.pop()
        nodes += 1
        if depth > MAX_DEPTH or nodes > MAX_NODES:
            raise AgentGuardrailViolation("AGENT_STATE_COMPLEXITY")
        if type(item) is str:
            if len(item) > max_bytes:
                raise AgentGuardrailViolation("AGENT_STATE_BUDGET")
            try:
                used += len(item.encode("utf-8")) + 2
            except UnicodeError:
                raise AgentGuardrailViolation("AGENT_STATE_ENCODING") from None
        elif type(item) is dict:
            if len(item) > MAX_NODES:
                raise AgentGuardrailViolation("AGENT_STATE_COMPLEXITY")
            used += 2 + 2 * len(item)
            for key, child in item.items():
                if type(key) is not str:
                    raise AgentGuardrailViolation("AGENT_STATE_TYPE")
                stack.append((key, depth + 1))
                stack.append((child, depth + 1))
        elif type(item) is list:
            if len(item) > MAX_NODES:
                raise AgentGuardrailViolation("AGENT_STATE_COMPLEXITY")
            used += 2 + len(item)
            stack.extend((child, depth + 1) for child in item)
        elif type(item) is int:
            if item.bit_length() > 128:
                raise AgentGuardrailViolation("AGENT_STATE_NUMBER")
            used += 40
        elif type(item) is float:
            if not math.isfinite(item):
                raise AgentGuardrailViolation("AGENT_STATE_NUMBER")
            used += 32
        elif item is None or type(item) is bool:
            used += 5
        else:
            raise AgentGuardrailViolation("AGENT_STATE_TYPE")
        if used > max_bytes:
            raise AgentGuardrailViolation("AGENT_STATE_BUDGET")
    # Exact serialized size includes escaping and punctuation.
    if len(json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":")).encode("utf-8")) > max_bytes:
        raise AgentGuardrailViolation("AGENT_STATE_BUDGET")
