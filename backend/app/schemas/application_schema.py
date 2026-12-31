"""Candidate job submission contracts. Applicant identity is server-owned."""
from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel 

from pydantic import Field, field_validator

from app.schemas.common_schema import BaseRequest, TenantDocumentResponse, ObjectIdString


class ApplicationSubmit(BaseRequest):
    cover_letter: str = Field(default="", max_length=5000)

    @field_validator("cover_letter")
    @classmethod
    def normalize_letter(cls, value: str) -> str:
        return value.strip()


class ApplicationStatus(StrEnum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    SHORTLISTED = "shortlisted"
    REJECTED = "rejected"


class ApplicationStatusChange(BaseRequest):
    status: ApplicationStatus
    reason: str | None = Field(default=None, max_length=3000)


class ApplicationStatusEvent(BaseModel):
    status: ApplicationStatus
    changed_at: datetime


class ApplicationResponse(TenantDocumentResponse):
    job_id: ObjectIdString
    candidate_id: ObjectIdString
    job_title: str
    status: ApplicationStatus
    status_history: list[ApplicationStatusEvent] = Field(default_factory=list)
    cover_letter: str
    submitted_at: datetime


class MyApplicationsResponse(BaseRequest):
    applications: list[ApplicationResponse]
    total: int
    limit: int
    offset: int
