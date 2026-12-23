"""Notification API controller marker; authorization lives in service.""" 
from app.services.notification_service import NotificationService


class NotificationController:
    def __init__(self, service: NotificationService):
        self.service = service

    async def inbox(self, token, unread_only, limit, offset):
        return await self.service.inbox(token, unread_only, limit, offset)

    async def read_all(self, token):
        return await self.service.read_all(token)

    async def read(self, token, notification_id):
        return await self.service.read(token, notification_id)
