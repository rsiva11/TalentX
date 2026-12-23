"""Organization-scoped job lifecycle endpoints (HR and company admin only)."""
from typing import Annotated
 
from bson import ObjectId
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.job_controller import JobController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.job_schema import JobCreate, JobListResponse, JobResponse, JobStatus, JobUpdate
from app.schemas.response import SuccessResponse
from app.services.job_service import JobService

router = APIRouter(prefix="/organizations/{tenant_id}/jobs", tags=["Recruitment Jobs"])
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


def controller(db: MongoDBDependency) -> JobController:
    return JobController(JobService(db))


JobControllerDependency = Annotated[JobController, Depends(controller)]


@router.post("", status_code=status.HTTP_201_CREATED, response_model=SuccessResponse[JobResponse])
async def create_job(tenant_id: str, body: JobCreate, token: Token, control: JobControllerDependency):
    return await control.create(token, oid(tenant_id), body)


@router.get("", response_model=SuccessResponse[JobListResponse])
async def list_jobs(tenant_id: str, token: Token, control: JobControllerDependency,
                    status_filter: JobStatus | None = Query(default=None, alias="status"),
                    limit: int = Query(default=20, ge=1, le=100),
                    offset: int = Query(default=0, ge=0, le=10000)):
    return await control.list(token, oid(tenant_id), status_filter, limit, offset)


@router.get("/{job_id}", response_model=SuccessResponse[JobResponse])
async def get_job(tenant_id: str, job_id: str, token: Token, control: JobControllerDependency):
    return await control.get(token, oid(tenant_id), oid(job_id))


@router.patch("/{job_id}", response_model=SuccessResponse[JobResponse])
async def edit_job(tenant_id: str, job_id: str, body: JobUpdate,
                   token: Token, control: JobControllerDependency):
    return await control.edit(token, oid(tenant_id), oid(job_id), body)


@router.post("/{job_id}/publish", response_model=SuccessResponse[JobResponse])
async def publish_job(tenant_id: str, job_id: str, token: Token,
                      control: JobControllerDependency):
    return await control.publish(token, oid(tenant_id), oid(job_id))


@router.post("/{job_id}/close", response_model=SuccessResponse[JobResponse])
async def close_job(tenant_id: str, job_id: str, token: Token,
                    control: JobControllerDependency):
    return await control.close(token, oid(tenant_id), oid(job_id))
