"""Presentation boundary for synthetic experiment diagnostics."""
from app.utils.responses import success_response

class PredictiveSuccessController:
    def __init__(self, service):
        self.service = service

    async def experiment(self, token, body):
        return success_response(
            await self.service.experiment(token, body),
            "Synthetic-only experiment complete; no real-person predictions",
        )
