"""Plain-text output admission; preserve evidence rather than rewriting it."""
import html
import re
import unicodedata

from app.guardrails.exceptions import InputGuardrailViolation
from app.guardrails.input.prompt_injection_guard import reject_role_markers
from app.inference.contracts import InvalidModelOutput

MAX_OUTPUT_BYTES = 128 * 1024
MAX_FIELD_BYTES = 32 * 1024
_ACTIVE_MARKUP = re.compile(
    r"<\s*/?\s*(?:script|iframe|object|embed|svg|math|style|link|meta|base|form|applet)\b"
    r"|<[^<>]{0,2048}\s(?:on[a-z]+|srcdoc)\s*="
    r"|\b(?:javascript|vbscript)\s*:|\bdata\s*:\s*text/html\b",
    re.IGNORECASE,
)
_BIDI = frozenset(range(0x202A, 0x202F)) | frozenset(range(0x2066, 0x206A))


def validate_output_text(value, *, max_bytes=MAX_OUTPUT_BYTES, allow_blank=False):
    if not isinstance(value, str) or len(value) > max_bytes:
        raise InvalidModelOutput("Model output exceeds text contract")
    try:
        if len(value.encode("utf-8")) > max_bytes:
            raise InvalidModelOutput("Model output exceeds byte limit")
    except UnicodeError:
        raise InvalidModelOutput("Model output contains invalid Unicode") from None
    if not allow_blank and not any(
        not c.isspace() and unicodedata.category(c) not in {"Cf", "Mn", "Me"}
        for c in value
    ):
        raise InvalidModelOutput("Model output is empty")
    if any((unicodedata.category(c) in {"Cc", "Cs"} and c not in "\t\r\n")
           or ord(c) in _BIDI for c in value):
        raise InvalidModelOutput("Model output contains unsafe characters")
    # Inspect decoded/normalized copies only. Do not mutate quotes, code or names.
    inspection = unicodedata.normalize("NFKC", html.unescape(value))
    inspection = "".join(c for c in inspection if unicodedata.category(c) != "Cf")
    try:
        reject_role_markers(inspection)
    except InputGuardrailViolation:
        raise InvalidModelOutput("Model output contains reserved control tokens") from None
    if _ACTIVE_MARKUP.search(inspection):
        raise InvalidModelOutput("Model output contains unsafe active markup")
    return value


def sanitize_generated_text(value):
    """Remove only outer whitespace; reject unsafe content instead of repairing it."""
    validate_output_text(value)
    return value.strip()
