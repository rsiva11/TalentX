"""Interview API controller."""
from app.services.interview_service import InterviewService
from app.utils.responses import success_response

 
class InterviewController:
    def __init__(self, service: InterviewService):
        self.service = service

    async def schedule(self, token, tenant_id, body):
        return success_response(await self.service.schedule(token, tenant_id, body), "Interview invitation emailed; valid for 24 hours")

    async def organization_list(self, token, tenant_id, limit, offset):
        return success_response(await self.service.organization_list(token, tenant_id, limit, offset))

    async def organization_get(self, token, tenant_id, interview_id):
        return success_response(await self.service.organization_get(token, tenant_id, interview_id))

    async def feedback(self, token, tenant_id, interview_id, body):
        return success_response(await self.service.feedback(token, tenant_id, interview_id, body), "Interview completed and feedback recorded")

    async def my_list(self, token, limit, offset):
        return success_response(await self.service.my_list(token, limit, offset))

    async def my_get(self, token, interview_id):
        return success_response(await self.service.my_get(token, interview_id))

    async def check_in(self, token, interview_id):
        return success_response(await self.service.check_in(token, interview_id), "Interview check-in recorded")
