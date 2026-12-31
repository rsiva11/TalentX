"""Conservative PII minimization for derived AI data, not identity storage."""
import re

_PATTERNS = (
    ("SECRET", re.compile(r"\b(?:Bearer\s+)?eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\b", re.I)),
    ("SECRET", re.compile(r"\b(?:password|api[_ -]?key|access[_ -]?token|refresh[_ -]?token|client[_ -]?secret)\s*[:=]\s*[^\s,;\"']{4,}", re.I)),
    ("EMAIL", re.compile(r"(?<![\w.+-])[\w.!#$%&'*+/=?^_`{|}~-]+@[\w-]+(?:\.[\w-]+)+", re.UNICODE)),
    ("PAN", re.compile(r"(?<![A-Za-z0-9])[A-Z]{5}[0-9]{4}[A-Z](?![A-Za-z0-9])", re.I)),
    ("AADHAAR", re.compile(r"(?<!\d)[2-9]\d{3}[ -]?\d{4}[ -]?\d{4}(?!\d)")),
    ("PHONE", re.compile(r"(?<![\w\d])(?:\+\d{1,3}[ .-]?)?(?:\(\d{2,4}\)[ .-]?)?\d(?:[ .-]?\d){9,13}(?![\w\d])")),
    ("DOB", re.compile(r"\b(?:date of birth|birth date|dob)\s*[:=-]?\s*\d{1,4}[-/.]\d{1,2}[-/.]\d{1,4}\b", re.I)),
    ("ADDRESS", re.compile(r"(?im)^[ \t]*(?:home address|residential address|postal address|address)\s*:\s*[^\r\n]+")),
)
MAX_SCAN_CHARS = 160000


def _patterns(known_names=()):
    # Known identity is supplied by the authenticated owner lookup, never a model.
    for name in known_names:
        if isinstance(name, str) and 2 <= len(name.strip()) <= 160:
            yield "NAME", re.compile(r"(?<!\w)" + re.escape(name.strip()) + r"(?!\w)", re.I)
    yield from _PATTERNS


def redact_text(text, *, known_names=()):
    if not isinstance(text, str) or len(text) > MAX_SCAN_CHARS:
        raise ValueError("PII scan input outside limits")
    for kind, pattern in _patterns(known_names):
        text = pattern.sub("[REDACTED_" + kind + "]", text)
    return text


def contains_pii(text, *, known_names=()):
    return redact_text(text, known_names=known_names) != text


def redact_fields(value):
    """For bounded JSON-like domain input only; preserve numbers and field names."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {key: redact_fields(child) for key, child in value.items()}
    if isinstance(value, list):
        return [redact_fields(child) for child in value]
    return value


def contains_marker(text):
    return bool(re.search(r"\[REDACTED_[A-Z_]+\]", text))
