"""HR job assessments and candidate-owned answer submissions."""
from typing import Annotated 

from bson import ObjectId
from fastapi import APIRouter, Depends, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.agents.questionnaire_preparation.schemas import QuestionGenerationRequest
from app.controllers.assessment_controller import AssessmentController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.assessment_schema import (
    AssessmentCreate, AssessmentManagement, AssessmentPublic,
    AssessmentSubmission, AssessmentAttemptResponse, AssessmentAttemptList,
    AssessmentQuestionCreate,
)
from app.schemas.response import SuccessResponse
from app.services.assessment_service import AssessmentService
from app.utils.responses import success_response

router = APIRouter(tags=["Recruitment Assessments"])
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


def controller(db: MongoDBDependency) -> AssessmentController:
    return AssessmentController(AssessmentService(db))


Controller = Annotated[AssessmentController, Depends(controller)]


@router.post("/organizations/{tenant_id}/assessments", status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[AssessmentManagement])
async def create_assessment(tenant_id: str, body: AssessmentCreate, token: Token, control: Controller):
    return success_response(await control.create(token, oid(tenant_id), body),
                            "Assessment draft created")


@router.post("/organizations/{tenant_id}/assessments/generate",
             status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[AssessmentManagement])
async def generate_mcq_draft(tenant_id: str, body: QuestionGenerationRequest,
                             token: Token, control: Controller):
    return success_response(
        await control.generate_draft(token, oid(tenant_id), body),
        "AI assessment draft created; review answer key before publishing",
    )


@router.get("/organizations/{tenant_id}/jobs/{job_id}/assessments",
            response_model=SuccessResponse[list[AssessmentPublic]])
async def job_assessments(tenant_id: str, job_id: str, token: Token, control: Controller):
    return success_response(await control.list_for_job(token, oid(tenant_id), oid(job_id)))


@router.put("/organizations/{tenant_id}/assessments/{assessment_id}/review",
            response_model=SuccessResponse[AssessmentManagement])
async def review_generated_mcqs(tenant_id: str, assessment_id: str,
                               questions: list[AssessmentQuestionCreate],
                               token: Token, control: Controller):
    return success_response(await control.review_ai_draft(
        token, oid(tenant_id), oid(assessment_id), questions,
    ), "AI question and answer key review recorded")


@router.post("/organizations/{tenant_id}/assessments/{assessment_id}/publish",
             response_model=SuccessResponse[AssessmentPublic])
async def publish_assessment(tenant_id: str, assessment_id: str, token: Token, control: Controller):
    return success_response(await control.publish(token, oid(tenant_id), oid(assessment_id)))


@router.post("/organizations/{tenant_id}/assessments/{assessment_id}/close",
             response_model=SuccessResponse[AssessmentPublic])
async def close_assessment(tenant_id: str, assessment_id: str, token: Token, control: Controller):
    return success_response(await control.close(token, oid(tenant_id), oid(assessment_id)))


@router.get("/organizations/{tenant_id}/assessments/{assessment_id}/results",
            response_model=SuccessResponse[AssessmentAttemptList])
async def assessment_results(tenant_id: str, assessment_id: str, token: Token, control: Controller,
                             limit: int = Query(default=20, ge=1, le=100),
                             offset: int = Query(default=0, ge=0, le=10000)):
    return success_response(await control.results(
        token, oid(tenant_id), oid(assessment_id), limit, offset,
    ))


@router.get("/applications/me/{application_id}/assessments",
            response_model=SuccessResponse[list[AssessmentPublic]])
async def my_assessments(application_id: str, token: Token, control: Controller):
    return success_response(await control.candidate_assessments(
        token, oid(application_id),
    ))


@router.post("/applications/me/{application_id}/assessments/{assessment_id}/submit",
             status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[AssessmentAttemptResponse])
async def submit_answers(application_id: str, assessment_id: str,
                         body: AssessmentSubmission, token: Token, control: Controller):
    return success_response(await control.submit(
        token, oid(application_id), oid(assessment_id), body,
    ), "Assessment answers submitted")


@router.get("/applications/me/{application_id}/assessments/{assessment_id}/result",
            response_model=SuccessResponse[AssessmentAttemptResponse])
async def my_assessment_result(application_id: str, assessment_id: str,
                               token: Token, control: Controller):
    return success_response(await control.my_result(
        token, oid(application_id), oid(assessment_id),
    ))
