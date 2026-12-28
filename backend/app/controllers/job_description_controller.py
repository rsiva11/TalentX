"""HR job-description draft preview controller."""
from app.utils.responses import success_response

class JobDescriptionController:
    def __init__(self, service):
        self.service = service

    async def generate(self, token, tenant_id, body):
        return success_response(
            await self.service.generate(token, tenant_id, body),
            "Generated editable job description preview; HR review required",
        )
