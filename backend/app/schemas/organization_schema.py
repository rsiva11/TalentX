"""Company self-registration, platform review and admin activation contracts.""" 
from typing import Literal

from pydantic import EmailStr, Field, HttpUrl

from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString


class OrganizationApplyRequest(BaseRequest):
    name: str = Field(min_length=2, max_length=160)
    admin_name: str = Field(min_length=2, max_length=120)
    admin_email: EmailStr
    website: HttpUrl | None = None
    description: str = Field(default="", max_length=2000)


class OrganizationApplicationResponse(BaseResponse):
    organization_id: ObjectIdString
    status: Literal["pending"] = "pending"


class OrganizationReviewResponse(BaseResponse):
    organization_id: ObjectIdString
    status: Literal["approved", "rejected"]
    notification_sent: bool


class OrganizationRejectRequest(BaseRequest):
    reason: str = Field(min_length=3, max_length=1000)


class OrganizationAdminActivateRequest(BaseRequest):
    token: str = Field(min_length=32, max_length=256)
    password: str = Field(min_length=12, max_length=1024)


class OrganizationAdminActivationResponse(BaseResponse):
    organization_id: ObjectIdString
    status: Literal["activated"] = "activated"


class PendingOrganizationResponse(BaseResponse):
    organization_id: ObjectIdString
    name: str
    admin_name: str
    admin_email: EmailStr
    status: Literal["pending"] = "pending"
