"""Public organization application and activation controller."""
from app.services.organization_service import OrganizationService
from app.utils.responses import success_response


class OrganizationController:
    def __init__(self, service: OrganizationService):
        self.service = service

    async def apply(self, body):
        return success_response(await self.service.apply(body), "Organization application submitted for approval")

    async def activate_admin(self, token, password):
        return success_response(await self.service.activate_admin(token, password), "Company admin account activated")
