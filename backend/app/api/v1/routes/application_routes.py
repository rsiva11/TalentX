"""Candidate-only job submission and personal application access."""
from typing import Annotated
 
from bson import ObjectId
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.application_controller import ApplicationController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.application_schema import (ApplicationResponse, ApplicationSubmit,
    MyApplicationsResponse, ApplicationStatus, ApplicationStatusChange)
from app.schemas.response import SuccessResponse
from app.services.application_service import ApplicationService

router = APIRouter(tags=["Job Applications"])
bearer = HTTPBearer(auto_error=False)


def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(access)]


def oid(raw: str) -> ObjectId:
    if not ObjectId.is_valid(raw):
        raise BadRequestException("Invalid identifier")
    return ObjectId(raw)


def controller(db: MongoDBDependency) -> ApplicationController:
    return ApplicationController(ApplicationService(db))


Controller = Annotated[ApplicationController, Depends(controller)]


@router.post("/jobs/{job_id}/applications", status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[ApplicationResponse])
async def submit_application(job_id: str, body: ApplicationSubmit, token: Token,
                             control: Controller):
    return await control.submit(token, oid(job_id), body)


@router.get("/applications/me", response_model=SuccessResponse[MyApplicationsResponse])
async def my_applications(token: Token, control: Controller,
                          limit: int = Query(default=20, ge=1, le=100),
                          offset: int = Query(default=0, ge=0, le=10000)):
    return await control.mine(token, limit, offset)


@router.get("/applications/me/{application_id}",
            response_model=SuccessResponse[ApplicationResponse])
async def my_application(application_id: str, token: Token, control: Controller):
    return await control.get_mine(token, oid(application_id))


@router.get("/organizations/{tenant_id}/applications",
            response_model=SuccessResponse[MyApplicationsResponse])
async def organization_applications(
    tenant_id: str, token: Token, control: Controller,
    job_id: str | None = Query(default=None),
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
):
    return await control.organization_list(
        token, oid(tenant_id), oid(job_id) if job_id else None,
        status_filter, limit, offset,
    )


@router.get("/organizations/{tenant_id}/applications/{application_id}",
            response_model=SuccessResponse[ApplicationResponse])
async def organization_application(
    tenant_id: str, application_id: str, token: Token, control: Controller,
):
    return await control.organization_get(token, oid(tenant_id), oid(application_id))


@router.patch("/organizations/{tenant_id}/applications/{application_id}/status",
              response_model=SuccessResponse[ApplicationResponse])
async def change_application_status(
    tenant_id: str, application_id: str, body: ApplicationStatusChange,
    token: Token, control: Controller,
):
    return await control.update_status(token, oid(tenant_id), oid(application_id), body)
