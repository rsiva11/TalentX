"""Exclude suspicious retrieved evidence instead of rewriting source text."""
from app.guardrails.exceptions import InputGuardrailViolation
from app.guardrails.input.prompt_injection_guard import inspect_fields


def safe_evidence(item: dict) -> bool:
    try:
        inspect_fields({"title": item["title"], "text": item["text"]})
    except (InputGuardrailViolation, KeyError, TypeError):
        return False
    return True
