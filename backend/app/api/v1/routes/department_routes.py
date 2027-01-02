from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.api.v1.controller_dependencies import provide_department_controller
from app.controllers.department_controller import DepartmentController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.department_schema import DepartmentInput, DepartmentUpdate, DepartmentResponse
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/organizations/{tenant_id}/departments", tags=["Departments"])
bearer = HTTPBearer(auto_error=False)

def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials

def oid(value):
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)

Token = Annotated[str, Depends(token)]
Control = Annotated[DepartmentController, Depends(provide_department_controller)]

@router.get("", response_model=SuccessResponse[list[DepartmentResponse]])
async def list_departments(tenant_id: str, access: Token, control: Control):
    return await control.list(access, oid(tenant_id))

@router.post("", response_model=SuccessResponse[DepartmentResponse], status_code=201)
async def create_department(tenant_id: str, body: DepartmentInput, access: Token, control: Control):
    return await control.create(access, oid(tenant_id), body)

@router.patch("/{department_id}", response_model=SuccessResponse[DepartmentResponse])
async def update_department(tenant_id: str, department_id: str, body: DepartmentUpdate, access: Token, control: Control):
    return await control.update(access, oid(tenant_id), oid(department_id), body)
