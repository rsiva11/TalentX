"""Explicit human approval; no agent-facing email-send HTTP endpoint."""
from typing import Annotated
from bson import ObjectId
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.v1.controller_dependencies import provide_email_controller
from app.controllers.email_controller import EmailController
from app.core.exceptions import BadRequestException, UnauthorizedException
from app.schemas.email_schema import EmailApproval, OfferApproval

router = APIRouter(tags=["Recruitment Email"])
bearer = HTTPBearer(auto_error=False)


def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]):
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


def oid(value):
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


Token = Annotated[str, Depends(access)]
Control = Annotated[EmailController, Depends(provide_email_controller)]


@router.post("/organizations/{tenant_id}/emails/approve", status_code=202)
async def approve_email(tenant_id: str, body: EmailApproval, token: Token, ctrl: Control):
    return await ctrl.approve(token, oid(tenant_id), body)


@router.post("/organizations/{tenant_id}/hiring/{hiring_id}/offer-letter/approve")
async def approve_offer(tenant_id: str, hiring_id: str, body: OfferApproval, token: Token, ctrl: Control):
    return await ctrl.approve_offer(token, oid(tenant_id), oid(hiring_id), body)


@router.get("/organizations/{tenant_id}/emails")
async def email_history(tenant_id: str, token: Token, ctrl: Control,
                        limit: int = Query(20, ge=1, le=100), offset: int = Query(0, ge=0, le=10000)):
    return await ctrl.history(token, oid(tenant_id), limit, offset)
