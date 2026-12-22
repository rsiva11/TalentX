"""Candidate-only job submission and personal application access."""
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.application_controller import ApplicationController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.application_schema import ApplicationResponse, ApplicationSubmit, MyApplicationsResponse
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
