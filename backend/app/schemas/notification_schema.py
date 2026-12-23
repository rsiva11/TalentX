"""User-scoped notifications; no private HR notes or raw secrets in messages.""" 
from datetime import datetime
from enum import StrEnum

from pydantic import Field

from app.schemas.common_schema import BaseResponse, ObjectIdString


class NotificationType(StrEnum):
    APPLICATION_STATUS = "application_status"
    INTERVIEW_INVITATION = "interview_invitation"
    HIRING_RECOMMENDATION = "hiring_recommendation"
    HIRING_DECISION = "hiring_decision"
    SUPPORT_NEW = "support_new"
    SUPPORT_REPLY = "support_reply"
    SUPPORT_ESCALATED = "support_escalated"
    SUPPORT_RESOLVED = "support_resolved"


class NotificationResponse(BaseResponse):
    id: ObjectIdString = Field(validation_alias="_id")
    type: NotificationType
    title: str
    message: str
    resource_type: str
    resource_id: ObjectIdString
    created_at: datetime
    read_at: datetime | None = None


class NotificationListResponse(BaseResponse):
    notifications: list[NotificationResponse]
    total: int
    unread_count: int
    limit: int
    offset: int

class ReadAllResponse(BaseResponse):
    marked_read: int
