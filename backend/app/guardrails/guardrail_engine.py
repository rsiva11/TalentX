"""Mandatory text admission boundary; independent of model availability."""
from app.guardrails.input.input_validator import validate_text


def enforce_input_guardrails(text: str, *, max_chars: int) -> str:
    return validate_text(text, max_chars=max_chars)
