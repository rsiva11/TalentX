"""Recruitment hiring recommendation and company admin decision contracts.""" 
from datetime import datetime
from enum import StrEnum

from pydantic import Field

from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString


class HiringStatus(StrEnum):
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    DECLINED = "declined"


class HiringRecommendationRequest(BaseRequest):
    application_id: ObjectIdString
    justification: str = Field(min_length=10, max_length=3000)


class HiringDecisionRequest(BaseRequest):
    decision: HiringStatus
    reason: str = Field(min_length=10, max_length=3000)


class HiringReviewResponse(BaseResponse):
    id: ObjectIdString = Field(validation_alias="_id")
    tenant_id: ObjectIdString
    application_id: ObjectIdString
    job_id: ObjectIdString
    candidate_id: ObjectIdString
    interview_id: ObjectIdString
    status: HiringStatus
    recommended_by: ObjectIdString
    justification: str
    recommended_at: datetime
    decided_by: ObjectIdString | None = None
    decided_at: datetime | None = None
    decision_reason: str | None = None


class HiringCandidateResponse(BaseResponse):
    application_id: ObjectIdString
    job_id: ObjectIdString
    status: HiringStatus
    decided_at: datetime | None = None


class HiringQueueResponse(BaseResponse):
    items: list[HiringReviewResponse]
    total: int
    limit: int
    offset: int
