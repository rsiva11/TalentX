"""HR-only job description preview (not automatically persisted or published)."""
from app.api.v1.controller_dependencies import provide_job_description_controller as controller
from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.agents.job_description_generator.schemas import (
    JobDescriptionGenerateRequest, GeneratedJobPreview,
)
from app.controllers.job_description_controller import JobDescriptionController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.response import SuccessResponse

router = APIRouter(
    prefix="/organizations/{tenant_id}/jobs", tags=["HR Job Description Generator"],
)
bearer = HTTPBearer(auto_error=False)

def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


@router.post("/generate-description", response_model=SuccessResponse[GeneratedJobPreview])
async def generate_description(
    tenant_id: str, body: JobDescriptionGenerateRequest,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[JobDescriptionController, Depends(controller)],
):
    if not ObjectId.is_valid(tenant_id):
        raise BadRequestException("Invalid organization identifier")
    return await control.generate(access_token, ObjectId(tenant_id), body)
