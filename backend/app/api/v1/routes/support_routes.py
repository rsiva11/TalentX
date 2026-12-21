"""Candidate support portal and separately authorized platform supporter endpoints."""
from typing import Annotated
from fastapi import APIRouter, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.exceptions import UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.response import SuccessResponse
from app.schemas.support_schema import (
    SupporterInviteRequest, SupporterActivateRequest, SupporterInviteResponse,
    SupporterActivateResponse, SupportQueryCreate, SupportReplyRequest,
    SupportTicketResponse, SupportQueueItem,
)
from app.services.support_service import SupportService
from app.utils.responses import success_response

router = APIRouter(tags=["Candidate Support"])
bearer = HTTPBearer(auto_error=False)
Credential = Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]

def access(credentials: HTTPAuthorizationCredentials | None) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials

@router.post("/platform/supporters/invite", response_model=SuccessResponse[SupporterInviteResponse])
async def invite_supporter(body: SupporterInviteRequest, db: MongoDBDependency, credentials: Credential):
    await SupportService(db).invite(access(credentials), str(body.email), body.full_name)
    return success_response(SupporterInviteResponse(), "Supporter invitation sent")

@router.post("/supporters/activate", response_model=SuccessResponse[SupporterActivateResponse])
async def activate_supporter(body: SupporterActivateRequest, db: MongoDBDependency):
    await SupportService(db).activate(body.token, body.password)
    return success_response(SupporterActivateResponse(), "Supporter account activated")

@router.post("/support/tickets", status_code=status.HTTP_201_CREATED,
             response_model=SuccessResponse[SupportTicketResponse])
async def create_ticket(body: SupportQueryCreate, db: MongoDBDependency, credentials: Credential):
    item = await SupportService(db).open_ticket(access(credentials), body.subject, body.message)
    return success_response(item, "Support ticket created")

@router.get("/support/tickets/me", response_model=SuccessResponse[list[SupportTicketResponse]])
async def my_tickets(db: MongoDBDependency, credentials: Credential):
    return success_response(await SupportService(db).my_tickets(access(credentials)))

@router.get("/platform/support/tickets", response_model=SuccessResponse[list[SupportQueueItem]])
async def support_queue(db: MongoDBDependency, credentials: Credential):
    return success_response(await SupportService(db).queue(access(credentials)))

@router.post("/platform/support/tickets/{ticket_id}/reply",
             response_model=SuccessResponse[SupportTicketResponse])
async def reply(ticket_id: str, body: SupportReplyRequest, db: MongoDBDependency, credentials: Credential):
    return success_response(await SupportService(db).reply(access(credentials), ticket_id, body.message))
