"""Limited explicit discriminatory-criterion screening, not a fairness certification."""
import re
import unicodedata
from app.observability.guardrail_metrics import SecurityEvent, record_security_event

from app.core.exceptions import BadRequestException

# Flag explicit requirements/exclusions, not neutral discussion of demographics.
_PATTERNS = (
    r"\b(?:male|female|men|women|unmarried|married|able.bodied)\s+only\b",
    r"\b(?:only|must be|prefer(?:red)?|reject|exclude|no)\s+(?:male|female|men|women|muslims?|hindus?|christians?|disabled(?: people)?|pregnant(?: women)?|unmarried|married)\b",
    r"\b(?:under|over|below|above)\s+\d{2}\s+years?\s+old\b",
    r"\b(?:age|gender|religion|caste|race|ethnicity|disability|pregnancy|marital status)\s+(?:requirement|preference|restriction)\b",
    r"\b(?:too old|too young|not a cultural fit)\b",
)
_CRITERIA = re.compile("|".join(_PATTERNS), re.I)


def flagged_criterion(text: str) -> bool:
    normalized = unicodedata.normalize("NFKC", text).casefold()
    normalized = "".join(c for c in normalized if unicodedata.category(c) != "Cf")
    flagged = bool(_CRITERIA.search(" ".join(normalized.split())))
    if flagged:
        record_security_event(SecurityEvent.FAIRNESS_FLAGGED)
    return flagged


def require_job_related_reason(text: str) -> None:
    if flagged_criterion(text):
        raise BadRequestException("Potentially discriminatory criterion; revise using verified job-related evidence")
