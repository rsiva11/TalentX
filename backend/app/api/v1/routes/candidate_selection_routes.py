"""Candidate-only resume-to-published-job preview."""
from app.api.v1.controller_dependencies import provide_candidate_selection_controller as controller
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agents.candidate_selection.schemas import MatchPreview
from app.schemas.candidate_advisory_schema import CandidateAdvisoryReport
from app.controllers.candidate_selection_controller import CandidateSelectionController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/candidates/matches", tags=["Candidate Matching"])
bearer = HTTPBearer(auto_error=False)


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials




def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.get("/jobs/{job_id}/resumes/{resume_id}", response_model=SuccessResponse[MatchPreview])
async def preview_match(job_id: str, resume_id: str,
                        access_token: Annotated[str, Depends(token)],
                        control: Annotated[CandidateSelectionController, Depends(controller)]):
    return await control.preview(access_token, oid(resume_id), oid(job_id))

@router.get(
    "/jobs/{job_id}/resumes/{resume_id}/advisory",
    response_model=SuccessResponse[CandidateAdvisoryReport],
)
async def candidate_advisory(
    job_id: str, resume_id: str,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[CandidateSelectionController, Depends(controller)],
):
    return await control.advisory(access_token, oid(resume_id), oid(job_id))
