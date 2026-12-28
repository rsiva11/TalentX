"""HTTP presentation boundary for candidate-owned audit reports."""
from app.utils.responses import success_response


class BiasAuditController:
    def __init__(self, service):
        self.service = service

    async def audit(self, token, resume_id, job_id):
        report = await self.service.audit(token, resume_id, job_id)
        return success_response(report, "Advisory match evidence audit")
