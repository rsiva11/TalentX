"""Bound text before encoding or invoking expensive inference."""
from app.guardrails.exceptions import InputGuardrailViolation


def validate_context_length(text: str, max_chars: int) -> None:
    if type(max_chars) is not int or not 1 <= max_chars <= 100_000:
        raise ValueError("Invalid input guardrail configuration")
    if len(text) > max_chars:
        raise InputGuardrailViolation("INPUT_TOO_LONG")
