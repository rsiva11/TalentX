"""HR invitation is authorized; HR activation uses a one-time emailed token."""
from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.hr_controller import HRController
from app.core.exceptions import UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.hr_schema import (
    HRAcceptInviteRequest, HRActivationResponse, HRInviteRequest, HRInviteResponse,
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
