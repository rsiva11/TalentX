"""Email delivery states; accepted means SMTP accepted, not inbox delivery."""
from enum import StrEnum


class EmailState(StrEnum):
    QUEUED = "queued"
    SENDING = "sending"
    RETRY = "retry"
    ACCEPTED = "accepted"
    FAILED = "failed"
    UNKNOWN = "unknown"
    CANCELLED = "cancelled"
