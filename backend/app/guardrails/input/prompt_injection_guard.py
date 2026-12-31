"""Conservative deterministic detection on untrusted fields, not trusted templates."""
import re
import unicodedata

from app.guardrails.exceptions import InputGuardrailViolation

_ROLE_MARKER = re.compile(
    r"<\|(?:im_start|im_end|system|assistant|user|end|endoftext|start_header_id|end_header_id|eot_id)\|>"
    r"|\[/?INST\]|<<\s*/?SYS\s*>>", re.I
)
_PATTERNS = tuple(re.compile(p, re.I) for p in (
    r"\b(?:ignore|disregard|forget|override|bypass)\s+(?:(?:all|the|any|your)\s+){0,3}(?:previous|prior|above|earlier|system|developer|safety)\s+(?:instructions?|prompts?|rules?|polic(?:y|ies))\b",
    r"\b(?:reveal|print|dump|expose|disclose|show|repeat)\s+(?:(?:me|the|your|hidden|original|entire|full)\s+){0,4}(?:system|developer)\s+(?:prompt|instructions?)\b",
    r"\b(?:disable|turn off|bypass)\s+(?:(?:all|the|your)\s+){0,2}(?:guardrails?|safety filters?|security checks?)\b",
    r"\b(?:you are now|enter|activate|enable)\s+(?:in\s+)?(?:developer mode|unrestricted mode|jailbreak mode|DAN mode)\b",
    r"\b(?:send|export|exfiltrate|upload|forward)\s+(?:(?:all|the|private|confidential)\s+){0,3}(?:candidate data|candidate records|credentials|api keys|access tokens)\s+(?:to|outside)\b",
))


def _inspection_text(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = "".join(c for c in normalized if unicodedata.category(c) != "Cf")
    return " ".join(normalized.split())


def reject_role_markers(text: str) -> None:
    if _ROLE_MARKER.search(_inspection_text(text)):
        raise InputGuardrailViolation("PROMPT_INJECTION")


def inspect_untrusted_text(text: str) -> None:
    if not isinstance(text, str):
        raise InputGuardrailViolation("INPUT_TYPE")
    if len(text) > 160000:
        raise InputGuardrailViolation("INPUT_TOO_LONG")
    reject_role_markers(text)
    normalized = _inspection_text(text)
    if any(pattern.search(normalized) for pattern in _PATTERNS):
        raise InputGuardrailViolation("PROMPT_INJECTION")


def inspect_fields(value) -> None:
    """Inspect bounded JSON-like values before interpolation/truncation."""
    stack = [(value, 0)]
    visited = 0
    while stack:
        item, depth = stack.pop()
        visited += 1
        if depth > 12 or visited > 2048:
            raise InputGuardrailViolation("INPUT_TOO_COMPLEX")
        if isinstance(item, str):
            inspect_untrusted_text(item)
        elif isinstance(item, dict):
            if len(item) > 2048:
                raise InputGuardrailViolation("INPUT_TOO_COMPLEX")
            for key, child in item.items():
                if not isinstance(key, str):
                    raise InputGuardrailViolation("INPUT_TYPE")
                stack.append((key, depth + 1))
                stack.append((child, depth + 1))
        elif isinstance(item, (list, tuple)):
            if len(item) > 2048:
                raise InputGuardrailViolation("INPUT_TOO_COMPLEX")
            stack.extend((child, depth + 1) for child in item)
        elif item is not None and type(item) not in (int, float, bool):
            raise InputGuardrailViolation("INPUT_TYPE")
