"""Interview API controller."""
from app.services.interview_service import InterviewService

 
class InterviewController:
    def __init__(self, service: InterviewService):
        self.service = service

    async def schedule(self, token, tenant_id, body):
        return await self.service.schedule(token, tenant_id, body)

    async def organization_list(self, token, tenant_id, limit, offset):
        return await self.service.organization_list(token, tenant_id, limit, offset)

    async def organization_get(self, token, tenant_id, interview_id):
        return await self.service.organization_get(token, tenant_id, interview_id)

    async def feedback(self, token, tenant_id, interview_id, body):
        return await self.service.feedback(token, tenant_id, interview_id, body)

    async def my_list(self, token, limit, offset):
        return await self.service.my_list(token, limit, offset)

    async def my_get(self, token, interview_id):
        return await self.service.my_get(token, interview_id)

    async def check_in(self, token, interview_id):
        return await self.service.check_in(token, interview_id)
