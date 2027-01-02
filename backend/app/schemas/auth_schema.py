"""Strict authentication and bearer token contracts."""
from typing import Literal

from pydantic import EmailStr, Field 
from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString


class LoginRequest(BaseRequest):
    email: EmailStr
    password: str = Field(min_length=1, max_length=1024)


class RefreshTokenRequest(BaseRequest):
    refresh_token: str = Field(min_length=32, max_length=4096)


class AccessTokenResponse(BaseResponse):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(gt=0)
    refresh_expires_in: int = Field(gt=0)


class LogoutResponse(BaseResponse):
    logged_out: Literal[True] = True


class MembershipInfo(BaseResponse):
    tenant_id: ObjectIdString
    role: Literal["organization_admin", "recruiter", "supporter", "candidate"]


class CurrentUserResponse(BaseResponse):
    id: ObjectIdString
    email: EmailStr
    tenant_id: ObjectIdString | None = None
    role: str | None = None
    account_type: str | None = None
    email_verified: bool = False
    memberships: list[MembershipInfo] = Field(default_factory=list)
