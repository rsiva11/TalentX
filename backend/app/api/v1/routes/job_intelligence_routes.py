"""Published job insights, bounded skill sample and candidate-owned suggestions."""
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agents.job_intelligence.schemas import (
    CandidateJobSuggestions, JobSkillInsight, JobSkillSample,
)
from app.controllers.job_intelligence_controller import JobIntelligenceController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.services.job_intelligence_service import JobIntelligenceService

router = APIRouter(tags=["Job Intelligence"])
bearer = HTTPBearer(auto_error=False)


def controller(db: MongoDBDependency) -> JobIntelligenceController:
    return JobIntelligenceController(JobIntelligenceService(db))


Control = Annotated[JobIntelligenceController, Depends(controller)]


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(token)]


def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.get("/job-intelligence/jobs/{job_id}",
            response_model=SuccessResponse[JobSkillInsight])
async def analyze_job_description(job_id: str, control: Control):
    return await control.analyze(oid(job_id))


@router.get("/organizations/{tenant_id}/jobs/{job_id}/intelligence",
            response_model=SuccessResponse[JobSkillInsight])
async def analyze_organization_job(
    tenant_id: str, job_id: str, control: Control, access_token: Token,
):
    return await control.analyze_organization_job(
        access_token, oid(tenant_id), oid(job_id),
    )


@router.get("/job-intelligence/skill-sample",
            response_model=SuccessResponse[JobSkillSample])
async def public_skill_sample(control: Control):
    return await control.sample()


@router.get("/candidates/job-intelligence/resumes/{resume_id}/recommendations",
            response_model=SuccessResponse[CandidateJobSuggestions])
async def candidate_job_recommendations(
    resume_id: str, control: Control, access_token: Token,
    limit: int = Query(default=10, ge=1, le=20),
):
    return await control.recommend(access_token, oid(resume_id), limit)
