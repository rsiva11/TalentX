"""Tenant-bound recruitment recommendation and human hiring approval APIs."""
from typing import Annotated 

from bson import ObjectId
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.hiring_controller import HiringController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.hiring_schema import (
    HiringCandidateResponse, HiringDecisionRequest, HiringQueueResponse,
    HiringRecommendationRequest, HiringReviewResponse, HiringStatus,
)
from app.schemas.response import SuccessResponse
from app.services.hiring_service import HiringService
from app.utils.responses import success_response

router = APIRouter(tags=["Recruitment Hiring Approval"])
bearer = HTTPBearer(auto_error=False)


def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(access)]


def oid(raw: str) -> ObjectId:
    if not ObjectId.is_valid(raw):
        raise BadRequestException("Invalid identifier")
    return ObjectId(raw)


def controller(db: MongoDBDependency) -> HiringController:
    return HiringController(HiringService(db))


Control = Annotated[HiringController, Depends(controller)]


@router.post("/organizations/{tenant_id}/hiring/recommendations",
             response_model=SuccessResponse[HiringReviewResponse],
             status_code=status.HTTP_201_CREATED)
async def recommend_hiring(tenant_id: str, body: HiringRecommendationRequest,
                           token: Token, ctrl: Control):
    return success_response(await ctrl.service.recommend(token, oid(tenant_id), body),
                            "Hiring recommendation submitted for company approval")


@router.get("/organizations/{tenant_id}/hiring/recommendations",
            response_model=SuccessResponse[HiringQueueResponse])
async def list_recommendations(tenant_id: str, token: Token, ctrl: Control,
                               status_filter: HiringStatus | None = Query(default=None, alias="status"),
                               limit: int = Query(default=20, ge=1, le=100),
                               offset: int = Query(default=0, ge=0, le=10000)):
    return success_response(await ctrl.service.list(
        token, oid(tenant_id), status_filter, limit, offset,
    ))


@router.get("/organizations/{tenant_id}/hiring/recommendations/{hiring_id}",
            response_model=SuccessResponse[HiringReviewResponse])
async def get_recommendation(tenant_id: str, hiring_id: str, token: Token, ctrl: Control):
    return success_response(await ctrl.service.get(token, oid(tenant_id), oid(hiring_id)))


@router.post("/organizations/{tenant_id}/hiring/recommendations/{hiring_id}/decision",
             response_model=SuccessResponse[HiringReviewResponse])
async def decide_hiring(tenant_id: str, hiring_id: str, body: HiringDecisionRequest,
                        token: Token, ctrl: Control):
    return success_response(await ctrl.service.decide(
        token, oid(tenant_id), oid(hiring_id), body,
    ), "Company hiring decision recorded")


@router.get("/applications/me/{application_id}/hiring-decision",
            response_model=SuccessResponse[HiringCandidateResponse])
async def my_hiring_decision(application_id: str, token: Token, ctrl: Control):
    return success_response(await ctrl.service.candidate_decision(
        token, oid(application_id),
    ))
