"""Exclude suspicious retrieved evidence instead of rewriting source text."""
from app.guardrails.exceptions import InputGuardrailViolation
from app.observability.guardrail_metrics import SecurityEvent, record_security_event
from app.guardrails.input.prompt_injection_guard import inspect_fields


def safe_evidence(item: dict) -> bool:
    try:
        inspect_fields({"title": item["title"], "text": item["text"]})
    except (InputGuardrailViolation, KeyError, TypeError):
        record_security_event(SecurityEvent.RETRIEVAL_EXCLUDED)
        return False
    return True
