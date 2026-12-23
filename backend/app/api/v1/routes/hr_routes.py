"""HR invitation is authorized; HR activation uses a one-time emailed token."""
from typing import Annotated 

from fastapi import APIRouter, Depends
from bson import ObjectId
from app.core.exceptions import BadRequestException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.hr_controller import HRController
from app.core.exceptions import UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.hr_schema import (
    HRAcceptInviteRequest, HRActivationResponse, HRInviteRequest, HRInviteResponse, HRInvitationInfo, HRInvitationActionResponse,
)
from app.schemas.response import SuccessResponse
from app.services.hr_service import HRService

router = APIRouter(tags=["HR Onboarding"])
bearer = HTTPBearer(auto_error=False)


def get_controller(db: MongoDBDependency) -> HRController:
    return HRController(HRService(db))


HRControllerDependency = Annotated[HRController, Depends(get_controller)]


@router.post(
    "/organizations/{tenant_id}/hr/invite",
    response_model=SuccessResponse[HRInviteResponse],
)
async def invite_hr(
    tenant_id: str,
    body: HRInviteRequest,
    controller: HRControllerDependency,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    if credentials is None:
        raise UnauthorizedException()
    return await controller.invite(tenant_id, credentials.credentials, body)


@router.post("/hr/activate", response_model=SuccessResponse[HRActivationResponse])
async def activate_hr(body: HRAcceptInviteRequest, controller: HRControllerDependency):
    return await controller.activate(body)


def _oid(raw: str) -> ObjectId:
    if not ObjectId.is_valid(raw):
        raise BadRequestException("Invalid identifier")
    return ObjectId(raw)


def _bearer(credentials: HTTPAuthorizationCredentials | None) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


@router.get(
    "/organizations/{tenant_id}/hr/invitations",
    response_model=SuccessResponse[list[HRInvitationInfo]],
)
async def list_hr_invitations(
    tenant_id: str, controller: HRControllerDependency,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    from app.utils.responses import success_response
    result = await controller.list_invitations(
        token=_bearer(credentials), tenant_id=_oid(tenant_id),
    )
    return success_response(result, "Organization HR invitations retrieved")


@router.post(
    "/organizations/{tenant_id}/hr/invitations/{invitation_id}/revoke",
    response_model=SuccessResponse[HRInvitationActionResponse],
)
async def revoke_hr_invitation(
    tenant_id: str, invitation_id: str, controller: HRControllerDependency,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    from app.utils.responses import success_response
    result = await controller.revoke_invitation(
        token=_bearer(credentials), tenant_id=_oid(tenant_id),
        invitation_id=_oid(invitation_id),
    )
    return success_response(result, "HR invitation revoked")


@router.post(
    "/organizations/{tenant_id}/hr/invitations/{invitation_id}/resend",
    response_model=SuccessResponse[HRInvitationActionResponse],
)
async def resend_hr_invitation(
    tenant_id: str, invitation_id: str, controller: HRControllerDependency,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    from app.utils.responses import success_response
    result = await controller.resend_invitation(
        token=_bearer(credentials), tenant_id=_oid(tenant_id),
        invitation_id=_oid(invitation_id),
    )
    return success_response(result, "Replacement HR invitation sent")
