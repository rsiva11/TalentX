"""Authenticated candidate-owned career development endpoint."""
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agents.career_coach.schemas import CareerPlan
from app.controllers.career_coach_controller import CareerCoachController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.services.career_coach_service import CareerCoachService

router = APIRouter(prefix="/candidates/career", tags=["Candidate Career Coach"])
bearer = HTTPBearer(auto_error=False)


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


def oid(raw: str) -> ObjectId:
    if not ObjectId.is_valid(raw):
        raise BadRequestException("Invalid identifier")
    return ObjectId(raw)


def controller(db: MongoDBDependency) -> CareerCoachController:
    return CareerCoachController(CareerCoachService(db))


@router.get("/jobs/{job_id}/resumes/{resume_id}/plan",
            response_model=SuccessResponse[CareerPlan])
async def career_development_plan(
    job_id: str, resume_id: str,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[CareerCoachController, Depends(controller)],
):
    return await control.plan(access_token, oid(resume_id), oid(job_id))
