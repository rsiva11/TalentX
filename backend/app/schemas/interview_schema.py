"""Recruitment interview invitations, candidate check-in and HR feedback contracts.""" 
from datetime import datetime, timezone
from enum import StrEnum

from pydantic import Field, HttpUrl, field_validator

from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString


class InterviewStatus(StrEnum):
    PENDING_DELIVERY = "pending_delivery"
    DELIVERY_UNKNOWN = "delivery_unknown"
    INVITED = "invited"
    CHECKED_IN = "checked_in"
    COMPLETED = "completed"
    MISSED = "missed"


class InterviewScheduleRequest(BaseRequest):
    application_id: ObjectIdString
    scheduled_at: datetime
    meeting_url: HttpUrl
    instructions: str = Field(default="", max_length=2000)

    @field_validator("scheduled_at")
    @classmethod
    def require_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("Interview time must include a timezone")
        return value.astimezone(timezone.utc)


class InterviewFeedbackRequest(BaseRequest):
    rating: int = Field(ge=1, le=5)
    notes: str = Field(min_length=10, max_length=4000)
    recommendation: str = Field(pattern="^(proceed|hold|reject)$")


class InterviewFeedbackResponse(BaseResponse):
    rating: int
    notes: str
    recommendation: str
    reviewed_by: ObjectIdString
    reviewed_at: datetime


class InterviewResponse(BaseResponse):
    id: ObjectIdString = Field(validation_alias="_id")
    tenant_id: ObjectIdString
    application_id: ObjectIdString
    job_id: ObjectIdString
    candidate_id: ObjectIdString
    scheduled_by: ObjectIdString
    scheduled_at: datetime
    sent_at: datetime | None = None
    expires_at: datetime | None = None
    status: InterviewStatus
    meeting_url: str
    instructions: str
    checked_in_at: datetime | None = None
    completed_at: datetime | None = None
    feedback: InterviewFeedbackResponse | None = None


class InterviewListResponse(BaseResponse):
    interviews: list[InterviewResponse]
    total: int
    limit: int
    offset: int
