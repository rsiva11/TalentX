"""Public organization registration and secure company-admin activation."""
from typing import Annotated 

from fastapi import APIRouter, Depends, status

from app.dependencies import MongoDBDependency
from app.schemas.organization_schema import (
    OrganizationAdminActivateRequest, OrganizationAdminActivationResponse,
    OrganizationApplicationResponse, OrganizationApplyRequest,
)
from app.schemas.response import SuccessResponse
from app.controllers.organization_controller import OrganizationController
from app.services.organization_service import OrganizationService

router = APIRouter(prefix="/organizations", tags=["Organization Onboarding"])

def get_controller(db: MongoDBDependency) -> OrganizationController:
    return OrganizationController(OrganizationService(db))


Control = Annotated[OrganizationController, Depends(get_controller)]



@router.post("/apply", status_code=status.HTTP_202_ACCEPTED,
             response_model=SuccessResponse[OrganizationApplicationResponse])
async def apply(body: OrganizationApplyRequest, control: Control):
    return await control.apply(body)


@router.post("/admin/activate",
             response_model=SuccessResponse[OrganizationAdminActivationResponse])
async def activate_admin(body: OrganizationAdminActivateRequest, control: Control):
    return await control.activate_admin(body.token, body.password)
