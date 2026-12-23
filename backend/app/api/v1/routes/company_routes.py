"""Recruitment company profile endpoints; HR onboarding lives in hr_routes."""
from typing import Annotated
 
from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.company_schema import CompanyProfileResponse, CompanyProfileUpdate
from app.schemas.response import SuccessResponse
from app.services.company_service import CompanyService
from app.utils.responses import success_response

router = APIRouter(prefix="/organizations/{tenant_id}", tags=["Company Recruitment Profile"])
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
