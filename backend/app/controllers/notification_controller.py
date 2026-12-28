"""Notification API controller marker; authorization lives in service.""" 
from app.services.notification_service import NotificationService
from app.schemas.notification_schema import ReadAllResponse
from app.utils.responses import success_response


class NotificationController:
    def __init__(self, service: NotificationService):
        self.service = service

    async def inbox(self, token, unread_only, limit, offset):
        return success_response(await self.service.inbox(token, unread_only, limit, offset))

    async def read_all(self, token):
        count = await self.service.read_all(token)
        return success_response(ReadAllResponse(marked_read=count), "Notifications marked read")

    async def read(self, token, notification_id):
        return success_response(await self.service.read(token, notification_id), "Notification marked read")
