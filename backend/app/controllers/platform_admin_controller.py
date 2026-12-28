"""Platform administrator approval controller; authorization belongs to service."""
from app.services.organization_service import OrganizationService
from app.utils.responses import success_response


class PlatformAdminController:
    def __init__(self, service: OrganizationService):
        self.service = service

    async def pending(self, token):
        return success_response(await self.service.pending(token))

    async def approve(self, token, organization_id):
        return success_response(await self.service.approve(token, organization_id), "Organization approved")

    async def reject(self, token, organization_id, reason):
        return success_response(await self.service.reject(token, organization_id, reason), "Organization rejected")

    async def resend_admin_invitation(self, token, organization_id):
        return success_response(await self.service.resend_admin_invitation(token, organization_id), "Company Admin setup invitation resent")
