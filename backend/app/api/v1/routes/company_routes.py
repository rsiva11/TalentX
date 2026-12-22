"""Approved company profile and company-admin employee directory endpoints."""
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.company_schema import (
    CompanyProfileResponse, CompanyProfileUpdate, EmployeeDirectoryResponse,
    EmployeeResponse, EmployeeStatusUpdate,
)
from app.schemas.response import SuccessResponse
from app.services.company_service import CompanyService
from app.utils.responses import success_response

router = APIRouter(prefix="/organizations/{tenant_id}", tags=["Company Management"])
bearer = HTTPBearer(auto_error=False)


def oid(raw: str) -> ObjectId:
    if not ObjectId.is_valid(raw):
        raise BadRequestException("Invalid identifier")
    return ObjectId(raw)


def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(access)]


@router.get("/profile", response_model=SuccessResponse[CompanyProfileResponse])
async def get_profile(tenant_id: str, db: MongoDBDependency, token: Token):
    result = await CompanyService(db).get_profile(token, oid(tenant_id))
    return success_response(result, "Company profile retrieved")


@router.patch("/profile", response_model=SuccessResponse[CompanyProfileResponse])
async def update_profile(tenant_id: str, body: CompanyProfileUpdate,
                         db: MongoDBDependency, token: Token):
    result = await CompanyService(db).update_profile(token, oid(tenant_id), body)
    return success_response(result, "Company profile updated")


@router.get("/employees", response_model=SuccessResponse[EmployeeDirectoryResponse])
async def list_employees(tenant_id: str, db: MongoDBDependency, token: Token,
                         limit: int = Query(default=20, ge=1, le=100),
                         offset: int = Query(default=0, ge=0, le=10000)):
    result = await CompanyService(db).list_employees(token, oid(tenant_id), limit, offset)
    return success_response(result, "Company employees retrieved")


@router.get("/employees/{membership_id}", response_model=SuccessResponse[EmployeeResponse])
async def get_employee(tenant_id: str, membership_id: str, db: MongoDBDependency, token: Token):
    result = await CompanyService(db).get_employee(token, oid(tenant_id), oid(membership_id))
    return success_response(result, "Employee retrieved")


@router.patch("/employees/{membership_id}/status",
              response_model=SuccessResponse[EmployeeResponse])
async def set_employee_status(tenant_id: str, membership_id: str, body: EmployeeStatusUpdate,
                              db: MongoDBDependency, token: Token):
    result = await CompanyService(db).set_employee_status(
        token, oid(tenant_id), oid(membership_id), body,
    )
    return success_response(result, "Employee status updated")
