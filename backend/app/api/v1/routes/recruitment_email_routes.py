"""Tenant-scoped recruitment communication endpoints."""
from typing import Annotated

from bson import ObjectId
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.v1.controller_dependencies import provide_recruitment_email_controller
from app.controllers.recruitment_email_controller import RecruitmentEmailController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.recruitment_email_schema import EmailApproval, EmailDraft

router = APIRouter(prefix="/organizations/{tenant_id}/recruitment-emails", tags=["Recruitment Email"])
bearer = HTTPBearer(auto_error=False)


def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


def oid(value: str):
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


Token = Annotated[str, Depends(access)]
Controller = Annotated[RecruitmentEmailController, Depends(provide_recruitment_email_controller)]


@router.post("")
async def create_draft(tenant_id: str, body: EmailDraft, token: Token, control: Controller):
    return await control.create(token, oid(tenant_id), body)


@router.get("")
async def history(tenant_id: str, token: Token, control: Controller,
                  limit: int = Query(default=20, ge=1, le=100),
                  offset: int = Query(default=0, ge=0, le=10000)):
    return await control.history(token, oid(tenant_id), limit, offset)


@router.get("/{email_id}")
async def status(tenant_id: str, email_id: str, token: Token, control: Controller):
    return await control.get(token, oid(tenant_id), oid(email_id))


@router.get("/{email_id}/preview")
async def preview(tenant_id: str, email_id: str, token: Token, control: Controller):
    return await control.get(token, oid(tenant_id), oid(email_id), True)


@router.post("/{email_id}/approve")
async def approve(tenant_id: str, email_id: str, body: EmailApproval, token: Token, control: Controller):
    return await control.approve(token, oid(tenant_id), oid(email_id), body)


@router.post("/{email_id}/cancel")
async def cancel(tenant_id: str, email_id: str, token: Token, control: Controller):
    return await control.cancel(token, oid(tenant_id), oid(email_id))
