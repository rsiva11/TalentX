"""Explicit two-model failover; never route to unapproved third-party endpoints."""


def fallback_for(primary: str, enabled: bool) -> str | None:
    if not enabled:
        return None
    if primary == "smollm":
        return "phi"
    if primary == "phi":
        return "smollm"
    return None
