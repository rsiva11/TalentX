"""Platform administrator approval controller; authorization belongs to service."""
from app.services.organization_service import OrganizationService


class PlatformAdminController:
    def __init__(self, service: OrganizationService):
        self.service = service

    async def pending(self, token):
        return await self.service.pending(token)

    async def approve(self, token, organization_id):
        return await self.service.approve(token, organization_id)

    async def reject(self, token, organization_id, reason):
        return await self.service.reject(token, organization_id, reason)

    async def resend_admin_invitation(self, token, organization_id):
        return await self.service.resend_admin_invitation(token, organization_id)
