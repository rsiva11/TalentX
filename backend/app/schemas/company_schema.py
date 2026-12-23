"""Approved company recruitment profile contracts.""" 
from datetime import datetime
from typing import Literal

from pydantic import Field, HttpUrl

from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString


class CompanyProfileUpdate(BaseRequest):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    website: HttpUrl | None = None
    description: str | None = Field(default=None, max_length=2000)


class CompanyProfileResponse(BaseResponse):
    organization_id: ObjectIdString
    name: str
    website: str | None = None
    description: str = ""
    status: Literal["approved"] = "approved"
    created_at: datetime
    updated_at: datetime

class CompanyEmployeeStatusUpdate(BaseRequest):
    """Only organization membership status can be changed, never account roles."""
    status: Literal["active", "inactive"]


class CompanyEmployeeResponse(BaseResponse):
    user_id: ObjectIdString
    email: str
    full_name: str
    role: Literal["recruiter"] = "recruiter"
    status: Literal["active", "inactive"]
    joined_at: datetime
    updated_at: datetime


class CompanyEmployeeListResponse(BaseResponse):
    employees: list[CompanyEmployeeResponse]
    total: int
    limit: int
    offset: int
