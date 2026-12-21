"""Candidate registration and email verification routes."""
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.controllers.candidate_controller import CandidateController
from app.dependencies import MongoDBDependency, RedisDependency
from app.schemas.candidate_schema import (
    CandidateActivationStatus, CandidateRegistrationRequest,
    CandidateRegistrationStatus, CandidateVerifyOTPRequest,
)
from app.schemas.response import SuccessResponse
from app.services.candidate_service import CandidateService

router = APIRouter(prefix="/candidates", tags=["Candidate Registration"])


def get_candidate_controller(db: MongoDBDependency, redis: RedisDependency) -> CandidateController:
    return CandidateController(CandidateService(db, redis))


CandidateControllerDependency = Annotated[CandidateController, Depends(get_candidate_controller)]


@router.post(
    "/register", status_code=status.HTTP_202_ACCEPTED,
    response_model=SuccessResponse[CandidateRegistrationStatus],
)
async def register(request: CandidateRegistrationRequest, controller: CandidateControllerDependency):
    return await controller.register(request)


@router.post(
    "/verify-email", response_model=SuccessResponse[CandidateActivationStatus],
)
async def verify_email(request: CandidateVerifyOTPRequest, controller: CandidateControllerDependency):
    return await controller.verify(request)
