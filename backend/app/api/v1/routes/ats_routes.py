"""Candidate ATS score first, followed by actionable builder suggestions.""" 
from app.api.v1.controller_dependencies import provide_ats_get_controller as get_controller
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.ats_schema import ATSResult
from app.schemas.response import SuccessResponse
from app.controllers.ats_controller import ATSController

router = APIRouter(prefix="/candidates/resumes", tags=["ATS Resume Check"])
bearer = HTTPBearer(auto_error=False)


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(token)]



Control = Annotated[ATSController, Depends(get_controller)]



def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.get("/{resume_id}/ats", response_model=SuccessResponse[ATSResult])
async def check_resume(resume_id: str, control: Control, access: Token,
                       job_id: str | None = Query(default=None)):
    return await control.check(
        access, oid(resume_id), oid(job_id) if job_id else None,
    )
