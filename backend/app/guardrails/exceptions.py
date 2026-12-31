"""Safe, stable input rejection without echoing untrusted content."""


class InputGuardrailViolation(ValueError):
    def __init__(self, code: str):
        self.code = code
        super().__init__(f"AI input rejected ({code})")
