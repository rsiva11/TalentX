"""Authenticated user inbox; only the recipient can read notifications."""
from typing import Annotated

from bson import ObjectId 
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.controllers.notification_controller import NotificationController

from app.core.exceptions import BadRequestException, UnauthorizedException
from app.dependencies import MongoDBDependency
from app.schemas.notification_schema import NotificationListResponse, NotificationResponse, ReadAllResponse
from app.schemas.response import SuccessResponse
from app.services.notification_service import NotificationService
from app.utils.responses import success_response

router = APIRouter(prefix="/notifications", tags=["Notifications"])
bearer = HTTPBearer(auto_error=False)


def access(credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]) -> str:
    if credentials is None:
        raise UnauthorizedException()
    return credentials.credentials


Token = Annotated[str, Depends(access)]


def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise BadRequestException("Invalid identifier")
    return ObjectId(value)


def get_controller(db: MongoDBDependency) -> NotificationController:
    return NotificationController(NotificationService(db))


Controller = Annotated[NotificationController, Depends(get_controller)]


@router.get("/me", response_model=SuccessResponse[NotificationListResponse])
async def my_notifications(token: Token, control: Controller,
                           unread_only: bool = Query(default=False),
                           limit: int = Query(default=20, ge=1, le=100),
                           offset: int = Query(default=0, ge=0, le=10000)):
    return success_response(await control.inbox(
        token, unread_only, limit, offset,
    ))


@router.patch("/me/read-all", response_model=SuccessResponse[ReadAllResponse])
async def read_all(token: Token, control: Controller):
    count = await control.read_all(token)
    return success_response(ReadAllResponse(marked_read=count), "Notifications marked read")


@router.patch("/me/{notification_id}/read", response_model=SuccessResponse[NotificationResponse])
async def read_notification(notification_id: str, token: Token, control: Controller):
    return success_response(await control.read(token, oid(notification_id)),
                            "Notification marked read")
