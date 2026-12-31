"""Reject sensitive content where redaction would change a source of truth."""
from app.guardrails.exceptions import InputGuardrailViolation
from app.security.pii_protection import contains_pii, redact_text


def require_minimized_text(text):
    if contains_pii(text):
        raise InputGuardrailViolation("PII_NOT_ALLOWED")


def minimize_prompt_text(text):
    return redact_text(text)
