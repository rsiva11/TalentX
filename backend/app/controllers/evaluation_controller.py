"""HTTP presentation of recruiter-only advisory panel."""
from app.utils.responses import success_response

class EvaluationController:
    def __init__(self, service):
        self.service = service

    async def panel(self, token, tenant_id, application_id):
        report = await self.service.panel(token, tenant_id, application_id)
        return success_response(report, "Evidence-based panel report; human review required")
