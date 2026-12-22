"""Candidate job submission contracts. Applicant identity is server-owned."""
from datetime import datetime
from typing import Literal

from pydantic import Field, field_validator

from app.schemas.common_schema import BaseRequest, TenantDocumentResponse, ObjectIdString


class ApplicationSubmit(BaseRequest):
    cover_letter: str = Field(default="", max_length=5000)

    @field_validator("cover_letter")
    @classmethod
    def normalize_letter(cls, value: str) -> str:
        return value.strip()


class ApplicationResponse(TenantDocumentResponse):
    job_id: ObjectIdString
    candidate_id: ObjectIdString
    job_title: str
    status: Literal["submitted"] = "submitted"
    cover_letter: str
    submitted_at: datetime


class MyApplicationsResponse(BaseRequest):
    applications: list[ApplicationResponse]
    total: int
    limit: int
    offset: int
