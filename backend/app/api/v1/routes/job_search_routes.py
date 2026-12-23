"""Candidate-facing job search and detail routes; no draft or closed job exposure."""
from typing import Annotated

from bson import ObjectId 
from fastapi import APIRouter, Depends, Query

from app.controllers.job_search_controller import JobSearchController
from app.core.exceptions import BadRequestException
from app.dependencies import MongoDBDependency
from app.schemas.job_schema import EmploymentType, WorkMode
from app.schemas.job_search_schema import JobSearchResponse, PublicJobResponse
from app.schemas.response import SuccessResponse
from app.services.job_search_service import JobSearchService

router = APIRouter(prefix="/jobs", tags=["Job Discovery"])


def get_controller(db: MongoDBDependency) -> JobSearchController:
    return JobSearchController(JobSearchService(db))


Controller = Annotated[JobSearchController, Depends(get_controller)]


def _oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.get("", response_model=SuccessResponse[JobSearchResponse])
async def search_jobs(
    control: Controller,
    q: str | None = Query(default=None, min_length=2, max_length=100),
    location: str | None = Query(default=None, min_length=2, max_length=100),
    skill: str | None = Query(default=None, min_length=1, max_length=80),
    employment_type: EmploymentType | None = None,
    work_mode: WorkMode | None = None,
    experience_years: int | None = Query(default=None, ge=0, le=60),
    organization_id: str | None = Query(default=None),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0, le=10000),
):
    return await control.search(
        q=q, location=location, skill=skill, employment_type=employment_type,
        work_mode=work_mode, experience_years=experience_years,
        organization_id=_oid(organization_id) if organization_id is not None else None,
        limit=limit, offset=offset,
    )


@router.get("/{job_id}", response_model=SuccessResponse[PublicJobResponse])
async def get_published_job(job_id: str, control: Controller):
    return await control.get(_oid(job_id))
