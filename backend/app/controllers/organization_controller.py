"""Public organization application and activation controller."""
from app.services.organization_service import OrganizationService


class OrganizationController:
    def __init__(self, service: OrganizationService):
        self.service = service

    async def apply(self, body):
        return await self.service.apply(body)

    async def activate_admin(self, token, password):
        return await self.service.activate_admin(token, password)
