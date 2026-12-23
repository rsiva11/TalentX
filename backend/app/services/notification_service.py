"""Notification inbox and best-effort domain-event publisher. 

Domain records remain authoritative. Notification write failures are logged rather
than converting completed hiring/interview/support actions into false API failures.
"""
import logging

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import PyMongoError

from app.core.exceptions import NotFoundException, UnauthorizedException
from app.repositories.notification_repository import NotificationRepository
from app.repositories.user_repository import UserRepository
from app.schemas.notification_schema import NotificationListResponse, NotificationResponse
from app.security.jwt_manager import decode_access_token

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, db: AsyncDatabase):
        self.repo = NotificationRepository(db)
        self.users = UserRepository(db)

    async def _recipient(self, token: str) -> ObjectId:
        owner = decode_access_token(token)
        user = await self.users.by_id(owner)
        if user is None or user.get("is_active") is not True or not user.get("email_verified"):
            raise UnauthorizedException()
        return owner

    async def inbox(self, token: str, unread_only: bool,
                    limit: int, offset: int) -> NotificationListResponse:
        user_id = await self._recipient(token)
        records, total, unread = await self.repo.list(user_id, unread_only, limit, offset)
        return NotificationListResponse(
            notifications=[NotificationResponse.model_validate(doc) for doc in records],
            total=total, unread_count=unread, limit=limit, offset=offset,
        )

    async def read(self, token: str, notification_id: ObjectId) -> NotificationResponse:
        user_id = await self._recipient(token)
        doc = await self.repo.mark_read(user_id, notification_id)
        if doc is None:
            raise NotFoundException("Notification not found")
        return NotificationResponse.model_validate(doc)

    async def read_all(self, token: str) -> int:
        return await self.repo.mark_all_read(await self._recipient(token))

    async def publish(self, recipient: ObjectId, kind: str, title: str,
                      message: str, resource_type: str, resource_id: ObjectId,
                      *, event_key: str, tenant_id: ObjectId | None = None) -> None:
        try:
            await self.repo.emit(recipient, kind, title, message, resource_type,
                                 resource_id, event_key, tenant_id)
        except PyMongoError:
            logger.exception("Notification delivery failed for event %s", event_key)

    async def notify_admins(self, tenant_id: ObjectId, kind: str, title: str,
                            message: str, resource_type: str, resource_id: ObjectId,
                            event_key: str) -> None:
        try:
            recipients = await self.repo.organization_admins(tenant_id)
        except PyMongoError:
            logger.exception("Unable to resolve organization notification recipients")
            return
        for recipient in recipients:
            await self.publish(recipient, kind, title, message, resource_type,
                               resource_id, event_key=event_key, tenant_id=tenant_id)

    async def notify_supporters(self, title: str, message: str,
                                ticket_id: ObjectId) -> None:
        try:
            recipients = await self.repo.platform_supporters()
        except PyMongoError:
            logger.exception("Unable to resolve support notification recipients")
            return
        for recipient in recipients:
            await self.publish(recipient, "support_new", title, message,
                               "support_ticket", ticket_id,
                               event_key="support_new:" + str(ticket_id))
