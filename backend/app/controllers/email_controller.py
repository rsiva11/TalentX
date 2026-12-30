"""HTTP response boundary for HR-approved email communication."""
from app.utils.responses import success_response


class EmailController:
    def __init__(self, service):
        self.service = service

    async def approve(self, token, tenant, body):
        return success_response(await self.service.approve(token, tenant, body), "Email approval recorded")

    async def approve_offer(self, token, tenant, hiring_id, body):
        return success_response(await self.service.approve_offer(token, tenant, hiring_id, body),
                                "Immutable offer letter approved")

    async def history(self, token, tenant, limit, offset):
        return success_response(await self.service.history(token, tenant, limit, offset), "Email delivery history")
