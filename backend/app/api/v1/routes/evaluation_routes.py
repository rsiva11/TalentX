from app.api.v1.controller_dependencies import provide_evaluation_controller as controller
"""Recruiter-only evidence-based panel endpoint."""
from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.agents.debate_panel.schemas import PanelReport
from app.controllers.evaluation_controller import EvaluationController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.response import SuccessResponse

router = APIRouter(tags=["Recruitment Evaluation"])
bearer = HTTPBearer(auto_error=False)

def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials

def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


@router.get("/organizations/{tenant_id}/applications/{application_id}/debate-panel",
            response_model=SuccessResponse[PanelReport])
async def debate_panel_report(
    tenant_id: str, application_id: str,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[EvaluationController, Depends(controller)],
):
    return await control.panel(access_token, oid(tenant_id), oid(application_id))
