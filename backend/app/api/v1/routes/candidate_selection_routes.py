"""Candidate-only resume-to-published-job preview."""
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agents.candidate_selection.schemas import MatchPreview
from app.controllers.candidate_selection_controller import CandidateSelectionController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.services.candidate_selection_service import CandidateSelectionService

router = APIRouter(prefix="/candidates/matches", tags=["Candidate Matching"])
bearer = HTTPBearer(auto_error=False)


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


def controller(db: MongoDBDependency):
    return CandidateSelectionController(CandidateSelectionService(db))


def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.get("/jobs/{job_id}/resumes/{resume_id}", response_model=SuccessResponse[MatchPreview])
async def preview_match(job_id: str, resume_id: str,
                        access_token: Annotated[str, Depends(token)],
                        control: Annotated[CandidateSelectionController, Depends(controller)]):
    return await control.preview(access_token, oid(resume_id), oid(job_id))
