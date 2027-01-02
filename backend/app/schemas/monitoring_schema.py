"""Read-only operational snapshot contracts."""
from app.schemas.common_schema import BaseResponse

class GuardrailEvent(BaseResponse):
    event: str
    timestamp: str

class AgentMetric(BaseResponse):
    name: str
    started: int
    active: int
    succeeded: int
    failed: int
    cancelled: int
    duration_seconds: float
    last_finished_at: str | None = None

class MonitoringSnapshot(BaseResponse):
    agents: list[AgentMetric]
    scope: str
    started_at: str
    counts: dict[str, int]
    inference: dict[str, float]
    recent_guardrails: list[GuardrailEvent]
    mcp_enabled: bool
    mcp_email_enabled: bool


class HistoricalRuntime(BaseResponse):
    scope: str
    started_at: str
    counts: dict[str, int]
    inference: dict[str, float]
    recent_guardrails: list[GuardrailEvent]

class HistoricalSnapshot(BaseResponse):
    worker: str
    captured_at: str
    runtime: HistoricalRuntime
    agents: list[AgentMetric]
