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
    SupportTicketResponse, SupportQueueItem, SupportEscalateRequest, SupportResolveRequest,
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
    item = await SupportService(db).open_ticket(access(credentials), body.subject, body.message,
                                                 body.destination.value, body.organization_id)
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

@router.get("/organizations/{tenant_id}/support/tickets",
            response_model=SuccessResponse[list[SupportQueueItem]])
async def company_support_queue(tenant_id: str, db: MongoDBDependency, credentials: Credential):
    from bson import ObjectId
    from app.core.exceptions import BadRequestException
    if not ObjectId.is_valid(tenant_id):
        raise BadRequestException("Invalid organization id")
    return success_response(await SupportService(db).queue(access(credentials), tenant_id=ObjectId(tenant_id)))


@router.post("/organizations/{tenant_id}/support/tickets/{ticket_id}/reply",
             response_model=SuccessResponse[SupportTicketResponse])
async def hr_support_reply(tenant_id: str, ticket_id: str, body: SupportReplyRequest,
                           db: MongoDBDependency, credentials: Credential):
    from bson import ObjectId
    from app.core.exceptions import BadRequestException
    if not ObjectId.is_valid(tenant_id):
        raise BadRequestException("Invalid organization id")
    return success_response(await SupportService(db).reply(
        access(credentials), ticket_id, body.message, tenant_id=ObjectId(tenant_id),
    ))


@router.post("/organizations/{tenant_id}/support/tickets/{ticket_id}/escalate",
             response_model=SuccessResponse[SupportTicketResponse])
async def hr_support_escalate(tenant_id: str, ticket_id: str, body: SupportEscalateRequest,
                              db: MongoDBDependency, credentials: Credential):
    from bson import ObjectId
    from app.core.exceptions import BadRequestException
    if not ObjectId.is_valid(tenant_id):
        raise BadRequestException("Invalid organization id")
    return success_response(await SupportService(db).escalate(
        access(credentials), ticket_id, body.reason, tenant_id=ObjectId(tenant_id),
    ))


@router.get("/organizations/{tenant_id}/support/tickets/escalated",
            response_model=SuccessResponse[list[SupportQueueItem]])
async def company_support_escalations(tenant_id: str, db: MongoDBDependency, credentials: Credential):
    from bson import ObjectId
    from app.core.exceptions import BadRequestException
    if not ObjectId.is_valid(tenant_id):
        raise BadRequestException("Invalid organization id")
    return success_response(await SupportService(db).queue(
        access(credentials), tenant_id=ObjectId(tenant_id), escalated=True,
    ))


@router.post("/organizations/{tenant_id}/support/tickets/{ticket_id}/resolve",
             response_model=SuccessResponse[SupportTicketResponse])
async def company_support_resolve(tenant_id: str, ticket_id: str, body: SupportResolveRequest,
                                  db: MongoDBDependency, credentials: Credential):
    from bson import ObjectId
    from app.core.exceptions import BadRequestException
    if not ObjectId.is_valid(tenant_id):
        raise BadRequestException("Invalid organization id")
    return success_response(await SupportService(db).resolve(
        access(credentials), ticket_id, body.message, tenant_id=ObjectId(tenant_id),
    ))


@router.post("/platform/support/tickets/{ticket_id}/escalate",
             response_model=SuccessResponse[SupportTicketResponse])
async def platform_support_escalate(ticket_id: str, body: SupportEscalateRequest,
                                    db: MongoDBDependency, credentials: Credential):
    return success_response(await SupportService(db).escalate(
        access(credentials), ticket_id, body.reason,
    ))


@router.get("/platform/support/tickets/escalated",
            response_model=SuccessResponse[list[SupportQueueItem]])
async def platform_support_escalations(db: MongoDBDependency, credentials: Credential):
    return success_response(await SupportService(db).queue(access(credentials), escalated=True))


@router.post("/platform/support/tickets/{ticket_id}/resolve",
             response_model=SuccessResponse[SupportTicketResponse])
async def platform_support_resolve(ticket_id: str, body: SupportResolveRequest,
                                   db: MongoDBDependency, credentials: Credential):
    return success_response(await SupportService(db).resolve(
        access(credentials), ticket_id, body.message,
    ))
