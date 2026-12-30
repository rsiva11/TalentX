"""HTTP serialization boundary."""
from app.services.recruitment_email_service import RecruitmentEmailService
from app.utils.responses import success_response


class RecruitmentEmailController:
    def __init__(self, service: RecruitmentEmailService):
        self.service = service

    async def create(self, token, tenant, body):
        return success_response(await self.service.create(token, tenant, body), "Email draft created")

    async def get(self, token, tenant, email_id, preview=False):
        return success_response(await self.service.get(token, tenant, email_id, preview=preview))

    async def history(self, token, tenant, limit, offset):
        return success_response(await self.service.history(token, tenant, limit, offset))

    async def approve(self, token, tenant, email_id, body):
        return success_response(await self.service.approve(token, tenant, email_id, body), "Approval recorded")

    async def cancel(self, token, tenant, email_id):
        return success_response(await self.service.cancel(token, tenant, email_id), "Email cancelled")
