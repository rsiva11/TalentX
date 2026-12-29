from app.api.v1.controller_dependencies import provide_predictive_success_controller as controller
"""Isolated platform-admin synthetic learning experiment endpoint."""
from typing import Annotated
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.agents.predictive_success.schemas import (
    SyntheticExperimentReport, SyntheticExperimentRequest,
)
from app.controllers.predictive_success_controller import PredictiveSuccessController
from app.core.exceptions import UnauthorizedException
from app.schemas.response import SuccessResponse

router = APIRouter(prefix="/platform/experiments", tags=["Platform Synthetic Experiments"])
bearer = HTTPBearer(auto_error=False)

def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


@router.post("/synthetic-learning", response_model=SuccessResponse[SyntheticExperimentReport])
async def synthetic_learning_experiment(
    body: SyntheticExperimentRequest,
    token: Annotated[str, Depends(access)],
    control: Annotated[PredictiveSuccessController, Depends(controller)],
):
    return await control.experiment(token, body)
