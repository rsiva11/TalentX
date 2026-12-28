"""Transport boundary for HR invitation workflows."""
from bson import ObjectId
 
from app.core.exceptions import BadRequestException
from app.schemas.hr_schema import (
    HRAcceptInviteRequest, HRActivationResponse, HRInviteRequest, HRInviteResponse,
)
from app.schemas.response import SuccessResponse
from app.services.hr_service import HRService
from app.utils.responses import success_response


class HRController:
    def __init__(self, service: HRService):
        self.service = service

    async def invite(self, tenant_id: str, token: str, data: HRInviteRequest) -> SuccessResponse[HRInviteResponse]:
        if not ObjectId.is_valid(tenant_id):
            raise BadRequestException("Invalid organization identifier")
        result = await self.service.invite(token=token, tenant_id=ObjectId(tenant_id), email=str(data.email))
        return success_response(result, "HR invitation sent")

    async def activate(self, data: HRAcceptInviteRequest) -> SuccessResponse[HRActivationResponse]:
        result = await self.service.activate(token=data.token, full_name=data.full_name, password=data.password)
        return success_response(result, "HR account activated")

    async def list_invitations(self, *, token, tenant_id):
        return success_response(await self.service.list_invitations(token=token, tenant_id=tenant_id), "Organization HR invitations retrieved")

    async def revoke_invitation(self, *, token, tenant_id, invitation_id):
        return success_response(await self.service.revoke_invitation(token=token, tenant_id=tenant_id, invitation_id=invitation_id), "HR invitation revoked")

    async def resend_invitation(self, *, token, tenant_id, invitation_id):
        return success_response(await self.service.resend_invitation(token=token, tenant_id=tenant_id, invitation_id=invitation_id), "Replacement HR invitation sent")
