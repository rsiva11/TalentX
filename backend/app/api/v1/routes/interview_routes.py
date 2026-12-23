"""HR interview invitations, candidate attendance, and recruitment feedback."""
from typing import Annotated
 
from bson import ObjectId
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.controllers.interview_controller import InterviewController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.interview_schema import (
    InterviewFeedbackRequest, InterviewListResponse, InterviewResponse,
    InterviewScheduleRequest,
)
from app.schemas.response import SuccessResponse
from app.services.interview_service import InterviewService
from app.utils.responses import success_response

router = APIRouter(tags=["Recruitment Interviews"])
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


def controller(db: MongoDBDependency) -> InterviewController:
    return InterviewController(InterviewService(db))


Control = Annotated[InterviewController, Depends(controller)]


@router.post("/organizations/{tenant_id}/interviews", status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[InterviewResponse])
async def schedule_interview(tenant_id: str, body: InterviewScheduleRequest,
                             token: Token, ctrl: Control):
    return success_response(await ctrl.service.schedule(token, oid(tenant_id), body),
                            "Interview invitation emailed; valid for 24 hours")


@router.get("/organizations/{tenant_id}/interviews",
            response_model=SuccessResponse[InterviewListResponse])
async def organization_interviews(tenant_id: str, token: Token, ctrl: Control,
                                  limit: int = Query(default=20, ge=1, le=100),
                                  offset: int = Query(default=0, ge=0, le=10000)):
    return success_response(await ctrl.service.organization_list(
        token, oid(tenant_id), limit, offset,
    ))


@router.get("/organizations/{tenant_id}/interviews/{interview_id}",
            response_model=SuccessResponse[InterviewResponse])
async def organization_interview(tenant_id: str, interview_id: str, token: Token, ctrl: Control):
    return success_response(await ctrl.service.organization_get(
        token, oid(tenant_id), oid(interview_id),
    ))


@router.post("/organizations/{tenant_id}/interviews/{interview_id}/feedback",
             response_model=SuccessResponse[InterviewResponse])
async def interview_feedback(tenant_id: str, interview_id: str, body: InterviewFeedbackRequest,
                             token: Token, ctrl: Control):
    return success_response(await ctrl.service.feedback(
        token, oid(tenant_id), oid(interview_id), body,
    ), "Interview completed and feedback recorded")


@router.get("/interviews/me", response_model=SuccessResponse[InterviewListResponse])
async def candidate_interviews(token: Token, ctrl: Control,
                               limit: int = Query(default=20, ge=1, le=100),
                               offset: int = Query(default=0, ge=0, le=10000)):
    return success_response(await ctrl.service.my_list(token, limit, offset))


@router.get("/interviews/me/{interview_id}", response_model=SuccessResponse[InterviewResponse])
async def candidate_interview(interview_id: str, token: Token, ctrl: Control):
    return success_response(await ctrl.service.my_get(token, oid(interview_id)))


@router.post("/interviews/me/{interview_id}/check-in",
             response_model=SuccessResponse[InterviewResponse])
async def interview_check_in(interview_id: str, token: Token, ctrl: Control):
    return success_response(await ctrl.service.check_in(token, oid(interview_id)),
                            "Interview check-in recorded")
