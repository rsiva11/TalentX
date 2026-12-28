"""Candidate-only audit of one job-to-resume advisory preview."""
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agents.bias_audit.schemas import BiasAuditReport
from app.controllers.bias_audit_controller import BiasAuditController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.services.bias_audit_service import BiasAuditService

router = APIRouter(prefix="/candidates/matches", tags=["Candidate Matching Audits"])
bearer = HTTPBearer(auto_error=False)


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


def controller(db: MongoDBDependency) -> BiasAuditController:
    return BiasAuditController(BiasAuditService(db))


def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.get(
    "/jobs/{job_id}/resumes/{resume_id}/audit",
    response_model=SuccessResponse[BiasAuditReport],
)
async def audit_candidate_match_route(
    job_id: str, resume_id: str,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[BiasAuditController, Depends(controller)],
):
    return await control.audit(access_token, oid(resume_id), oid(job_id))
