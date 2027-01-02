"""Read-only operational snapshot contracts."""
from app.schemas.common_schema import BaseResponse

class GuardrailEvent(BaseResponse):
    event: str
    timestamp: str

class MonitoringSnapshot(BaseResponse):
    scope: str
    started_at: str
    counts: dict[str, int]
    inference: dict[str, float]
    recent_guardrails: list[GuardrailEvent]
    mcp_enabled: bool
    mcp_email_enabled: bool
