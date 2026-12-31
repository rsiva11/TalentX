"""Exact argument contracts for the local email capability boundary."""
import re
import unicodedata
from datetime import datetime
from urllib.parse import urlsplit

from email_validator import EmailNotValidError, validate_email

from app.guardrails.tools.tool_allowlist import SUBMISSION_TOOLS, require_tool
from app.observability.guardrail_metrics import SecurityEvent, record_security_event

_FIELDS = {
    "send_candidate_verification_code": {"email", "otp"},
    "send_hr_invitation": {"email", "token", "organization_name", "expires_hours"},
    "send_company_admin_invitation": {"email", "token", "organization_name", "expires_hours"},
    "send_organization_rejection": {"email", "organization_name", "reason"},
    "send_supporter_invitation": {"email", "token", "expires_hours"},
    "send_password_reset": {"email", "token", "expires_minutes"},
    "send_interview_invitation": {"email", "organization_name", "job_title",
                                  "available_at", "meeting_url", "expires_at"},
    "recruitment_email_status": {"access_token", "tenant_id", "email_id"},
    "recruitment_email_history": {"access_token", "tenant_id", "limit", "offset"},
}
_FIELDS.update({name: {"tenant_id", "email_id", "lease"} for name in SUBMISSION_TOOLS})
_LIMITS = {"email": 320, "otp": 12, "token": 256, "organization_name": 160,
           "reason": 4000, "job_title": 160, "available_at": 64, "expires_at": 64,
           "meeting_url": 2048, "access_token": 8192, "tenant_id": 24,
           "email_id": 24, "lease": 32}
_INT_RANGES = {"expires_hours": (48, 48), "expires_minutes": (30, 30),
               "limit": (1, 100), "offset": (0, 10000)}


def _fail():
    record_security_event(SecurityEvent.TOOL_ARGUMENT_REJECTED)
    raise ValueError("MCP_INVALID_ARGUMENTS")


def validate_arguments(name, arguments):
    require_tool(name)
    if type(arguments) is not dict or len(arguments) > 8:
        _fail()
    data = dict(arguments)
    if name == "recruitment_email_history":
        data.setdefault("limit", 20)
        data.setdefault("offset", 0)
    if data.keys() != _FIELDS[name]:
        _fail()
    for key, value in data.items():
        if key in _INT_RANGES:
            low, high = _INT_RANGES[key]
            if type(value) is not int or not low <= value <= high:
                _fail()
            continue
        if type(value) is not str or not 1 <= len(value) <= _LIMITS[key] or not value.strip():
            _fail()
        if any(unicodedata.category(c) in {"Cc", "Cs"} and
               not (key == "reason" and c in "\n\t\r") for c in value):
            _fail()
        if key in {"tenant_id", "email_id"} and not re.fullmatch(r"[0-9a-fA-F]{24}", value):
            _fail()
        if key == "lease" and not re.fullmatch(r"[0-9a-f]{32}", value):
            _fail()
        if key == "token" and not re.fullmatch(r"[A-Za-z0-9_-]{32,256}", value):
            _fail()
        if key == "otp" and not re.fullmatch(r"[0-9]{4,12}", value):
            _fail()
        if key == "access_token" and not re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", value):
            _fail()
        if key == "email":
            try:
                validate_email(value, check_deliverability=False)
            except EmailNotValidError:
                _fail()
    if name == "send_interview_invitation":
        try:
            url = urlsplit(data["meeting_url"])
            starts = datetime.fromisoformat(data["available_at"])
            ends = datetime.fromisoformat(data["expires_at"])
            if (url.scheme not in {"http", "https"} or not url.hostname or
                    url.username is not None or url.password is not None or
                    starts.tzinfo is None or ends.tzinfo is None or
                    (ends - starts).total_seconds() != 86400):
                _fail()
        except (ValueError, OverflowError):
            _fail()
    return data
