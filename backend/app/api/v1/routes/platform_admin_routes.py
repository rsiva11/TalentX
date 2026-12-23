"""Platform Admin-only organization approval and rejection."""
from typing import Annotated 

from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.organization_schema import (
    OrganizationRejectRequest, OrganizationReviewResponse, PendingOrganizationResponse,
)
from app.schemas.response import SuccessResponse
from app.controllers.platform_admin_controller import PlatformAdminController
from app.services.organization_service import OrganizationService
from app.utils.responses import success_response

router = APIRouter(prefix="/platform/organizations", tags=["Platform Organization Review"])
bearer = HTTPBearer(auto_error=False)

def get_controller(db: MongoDBDependency) -> PlatformAdminController:
    return PlatformAdminController(OrganizationService(db))


Control = Annotated[PlatformAdminController, Depends(get_controller)]



def authorization(credentials: HTTPAuthorizationCredentials | None) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


def identifier(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid organization identifier")
    return ObjectId(value)


@router.get("/pending", response_model=SuccessResponse[list[PendingOrganizationResponse]])
async def pending(
    control: Control,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    items = await control.pending(authorization(credentials))
    return success_response(items)


@router.post("/{organization_id}/approve",
             response_model=SuccessResponse[OrganizationReviewResponse])
async def approve(
    organization_id: str,
    control: Control,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    item = await control.approve(
        authorization(credentials), identifier(organization_id),
    )
    return success_response(item, "Organization approved")


@router.post("/{organization_id}/reject",
             response_model=SuccessResponse[OrganizationReviewResponse])
async def reject(
    organization_id: str,
    body: OrganizationRejectRequest,
    control: Control,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    item = await control.reject(
        authorization(credentials), identifier(organization_id), body.reason,
    )
    return success_response(item, "Organization rejected")


@router.post("/{organization_id}/resend-admin-invitation",
             response_model=SuccessResponse[OrganizationReviewResponse])
async def resend_admin_invitation(
    organization_id: str,
    control: Control,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
):
    item = await control.resend_admin_invitation(
        authorization(credentials), identifier(organization_id),
    )
    return success_response(item, "Company Admin setup invitation resent")
