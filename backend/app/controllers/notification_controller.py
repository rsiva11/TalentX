"""Notification API controller marker; authorization lives in service.""" 
from app.services.notification_service import NotificationService


class NotificationController:
    def __init__(self, service: NotificationService):
        self.service = service
