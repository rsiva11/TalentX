"""Recruitment job lifecycle API contracts.""" 
from datetime import datetime
from enum import StrEnum

from pydantic import Field, field_validator, model_validator

from app.schemas.common_schema import BaseRequest, TenantDocumentResponse, ObjectIdString


class JobStatus(StrEnum):
    DRAFT = "draft"
    PUBLISHED = "published"
    CLOSED = "closed"


class EmploymentType(StrEnum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    INTERNSHIP = "internship"


class WorkMode(StrEnum):
    ONSITE = "onsite"
    HYBRID = "hybrid"
    REMOTE = "remote"


class JobFields(BaseRequest):
    title: str = Field(min_length=3, max_length=160)
    description: str = Field(min_length=20, max_length=12000)
    location: str = Field(min_length=2, max_length=160)
    employment_type: EmploymentType
    work_mode: WorkMode
    required_skills: list[str] = Field(default_factory=list, max_length=40)
    experience_min_years: int = Field(default=0, ge=0, le=60)
    experience_max_years: int | None = Field(default=None, ge=0, le=60)
    salary_lpa_min: float | None = Field(default=None, gt=0, le=1000)
    salary_lpa_max: float | None = Field(default=None, gt=0, le=1000)

    @field_validator("title", "description", "location")
    @classmethod
    def nonblank(cls, value: str) -> str:
        result = value.strip()
        if not result:
            raise ValueError("Field must not be empty")
        return result

    @field_validator("required_skills")
    @classmethod
    def normalize_skills(cls, values: list[str]) -> list[str]:
        cleaned = [item.strip() for item in values]
        if any(not item or len(item) > 80 for item in cleaned):
            raise ValueError("Each skill must contain 1-80 characters")
        if len({item.casefold() for item in cleaned}) != len(cleaned):
            raise ValueError("Duplicate required skills")
        return cleaned

    @model_validator(mode="after")
    def validate_experience(self):
        if self.experience_max_years is not None and self.experience_max_years < self.experience_min_years:
            raise ValueError("Maximum experience must be at least the minimum")
        if (self.salary_lpa_min is None) != (self.salary_lpa_max is None):
            raise ValueError("Both salary LPA bounds must be provided together")
        if self.salary_lpa_min is not None and self.salary_lpa_max < self.salary_lpa_min:
            raise ValueError("Maximum LPA must be at least minimum LPA")
        return self


class JobCreate(JobFields):
    """New job always starts as a draft; status cannot be supplied by clients."""


class JobUpdate(BaseRequest):
    title: str | None = Field(default=None, min_length=3, max_length=160)
    description: str | None = Field(default=None, min_length=20, max_length=12000)
    location: str | None = Field(default=None, min_length=2, max_length=160)
    employment_type: EmploymentType | None = None
    work_mode: WorkMode | None = None
    required_skills: list[str] | None = Field(default=None, max_length=40)
    experience_min_years: int | None = Field(default=None, ge=0, le=60)
    experience_max_years: int | None = Field(default=None, ge=0, le=60)
    salary_lpa_min: float | None = Field(default=None, gt=0, le=1000)
    salary_lpa_max: float | None = Field(default=None, gt=0, le=1000)

    @field_validator("title", "description", "location")
    @classmethod
    def nonblank(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Field must not be empty")
        return value

    @field_validator("required_skills")
    @classmethod
    def normalize_skills(cls, values: list[str] | None) -> list[str] | None:
        if values is None:
            return values
        cleaned = [item.strip() for item in values]
        if any(not item or len(item) > 80 for item in cleaned):
            raise ValueError("Each skill must contain 1-80 characters")
        if len({item.casefold() for item in cleaned}) != len(cleaned):
            raise ValueError("Duplicate required skills")
        return cleaned


class JobResponse(TenantDocumentResponse):
    title: str
    description: str
    location: str
    employment_type: EmploymentType
    work_mode: WorkMode
    required_skills: list[str]
    experience_min_years: int
    experience_max_years: int | None
    salary_lpa_min: float | None = None
    salary_lpa_max: float | None = None
    status: JobStatus
    created_by: ObjectIdString
    published_at: datetime | None = None
    closed_at: datetime | None = None


class JobListResponse(BaseRequest):
    jobs: list[JobResponse]
    total: int
    limit: int
    offset: int
