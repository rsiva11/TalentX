"""HTTP boundary for workforce operations."""
from app.services.workforce_service import WorkforceService
from app.utils.responses import success_response

class WorkforceController:
    def __init__(self, service: WorkforceService):
        self.service = service

    async def list(self, token, tenant, limit, offset):
        return success_response(await self.service.list(token, tenant, limit, offset))

    async def update(self, token, tenant, member, body):
        return success_response(await self.service.update(token, tenant, member, body))
