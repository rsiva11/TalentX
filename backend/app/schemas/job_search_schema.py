"""Safe, public-facing published job search response schemas.""" 
from datetime import datetime

from pydantic import Field

from app.schemas.common_schema import BaseResponse, ObjectIdString
from app.schemas.job_schema import EmploymentType, WorkMode


class PublicJobResponse(BaseResponse):
    id: ObjectIdString = Field(validation_alias="_id")
    organization_id: ObjectIdString = Field(validation_alias="tenant_id")
    company_name: str
    title: str
    description: str
    location: str
    employment_type: EmploymentType
    work_mode: WorkMode
    required_skills: list[str]
    experience_min_years: int
    experience_max_years: int | None = None
    published_at: datetime


class JobSearchResponse(BaseResponse):
    jobs: list[PublicJobResponse]
    total: int
    limit: int
    offset: int
