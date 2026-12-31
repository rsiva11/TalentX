"""Safe, stable input rejection without echoing untrusted content."""
from app.observability.guardrail_metrics import SecurityEvent, record_security_event


class InputGuardrailViolation(ValueError):
    def __init__(self, code: str):
        record_security_event(SecurityEvent.INPUT_REJECTED)
        self.code = code
        super().__init__(f"AI input rejected ({code})")
