"""Recruiter-only workflow control; authorization enforced in service."""
from typing import Annotated
from uuid import UUID

from bson import ObjectId
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field

from app.api.v1.controller_dependencies import provide_workflow_controller
from app.controllers.workflow_controller import WorkflowController
from app.core.exceptions import BadRequestException, UnauthorizedException

router = APIRouter(tags=["Recruitment Workflows"])
bearer = HTTPBearer(auto_error=False)


class ReviewBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approved: bool
    note: str = Field(default="", max_length=1000)


def token(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


def run_id(value: str) -> str:
    try:
        return str(UUID(value))
    except ValueError:
        raise BadRequestException("Invalid workflow identifier") from None


@router.post("/organizations/{tenant_id}/applications/{application_id}/workflows")
async def start_workflow(
    tenant_id: str, application_id: str,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[WorkflowController, Depends(provide_workflow_controller)],
):
    return await control.start(access_token, oid(tenant_id), oid(application_id))


@router.get("/organizations/{tenant_id}/workflows/{thread_id}")
async def get_workflow(
    tenant_id: str, thread_id: str,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[WorkflowController, Depends(provide_workflow_controller)],
):
    return await control.get(access_token, oid(tenant_id), run_id(thread_id))


@router.post("/organizations/{tenant_id}/workflows/{thread_id}/review")
async def review_workflow(
    tenant_id: str, thread_id: str, body: ReviewBody,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[WorkflowController, Depends(provide_workflow_controller)],
):
    return await control.review(access_token, oid(tenant_id), run_id(thread_id), body)


@router.post("/organizations/{tenant_id}/workflows/{thread_id}/cancel")
async def cancel_workflow(
    tenant_id: str, thread_id: str,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[WorkflowController, Depends(provide_workflow_controller)],
):
    return await control.cancel(access_token, oid(tenant_id), run_id(thread_id))


@router.post("/organizations/{tenant_id}/workflows/{thread_id}/recover")
async def recover_workflow(
    tenant_id: str, thread_id: str,
    access_token: Annotated[str, Depends(token)],
    control: Annotated[WorkflowController, Depends(provide_workflow_controller)],
):
    return await control.recover(access_token, oid(tenant_id), run_id(thread_id))
