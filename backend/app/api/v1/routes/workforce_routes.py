"""Company-admin workforce and organization audit routes."""
from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.api.v1.controller_dependencies import provide_workforce_controller, provide_audit_get_controller
from app.controllers.workforce_controller import WorkforceController
from app.controllers.audit_controller import AuditController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.workforce_schema import StaffMember, StaffPage, StaffUpdate
from app.schemas.audit_schema import SecurityAuditItem
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/organizations/{tenant_id}", tags=["Organization Workforce"])
bearer = HTTPBearer(auto_error=False)

def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials

def oid(raw: str) -> ObjectId:
    if not ObjectId.is_valid(raw):
        raise BadRequestException("Invalid identifier")
    return ObjectId(raw)

Token = Annotated[str, Depends(token)]
Control = Annotated[WorkforceController, Depends(provide_workforce_controller)]
Audit = Annotated[AuditController, Depends(provide_audit_get_controller)]

@router.get("/workforce", response_model=SuccessResponse[StaffPage])
async def list_staff(tenant_id: str, access: Token, control: Control,
                     limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=10000)):
    return await control.list(access, oid(tenant_id), limit, offset)

@router.patch("/workforce/{member_id}", response_model=SuccessResponse[StaffMember])
async def update_staff(tenant_id: str, member_id: str, body: StaffUpdate, access: Token, control: Control):
    return await control.update(access, oid(tenant_id), oid(member_id), body)

@router.get("/audit", response_model=SuccessResponse[list[SecurityAuditItem]])
async def organization_audit(tenant_id: str, access: Token, control: Audit,
                             limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0, le=10000)):
    return await control.organization_events(access, oid(tenant_id), limit=limit, offset=offset)
