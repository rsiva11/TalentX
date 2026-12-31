"""Deterministic text integrity checks; preserve valid Unicode verbatim."""
import unicodedata

from app.guardrails.exceptions import InputGuardrailViolation
from app.guardrails.input.context_limit_guard import validate_context_length

# Directional overrides/isolates can conceal the logical order of instructions.
_BIDI = frozenset(chr(cp) for cp in (*range(0x202A, 0x202F), *range(0x2066, 0x206A)))


def validate_text(text: str, *, max_chars: int) -> str:
    if not isinstance(text, str):
        raise InputGuardrailViolation("INPUT_TYPE")
    validate_context_length(text, max_chars)
    if not text.strip():
        raise InputGuardrailViolation("INPUT_EMPTY")
    visible = False
    for char in text:
        category = unicodedata.category(char)
        if char in _BIDI or category == "Cs" or (category == "Cc" and char not in "\t\n\r"):
            raise InputGuardrailViolation("INPUT_INVALID_CHARACTER")
        if not char.isspace() and category not in {"Cf", "Mn", "Me"}:
            visible = True
    if not visible:
        raise InputGuardrailViolation("INPUT_EMPTY")
    return text
