"""Approved-company profile and tenant-scoped employee management contracts."""
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, HttpUrl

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


class EmployeeResponse(BaseResponse):
    membership_id: ObjectIdString
    user_id: ObjectIdString
    full_name: str
    email: EmailStr
    role: Literal["organization_admin", "recruiter"]
    status: Literal["active", "suspended"]
    joined_at: datetime


class EmployeeStatusUpdate(BaseRequest):
    status: Literal["active", "suspended"]


class EmployeeDirectoryResponse(BaseResponse):
    employees: list[EmployeeResponse]
    total: int
    limit: int
    offset: int
