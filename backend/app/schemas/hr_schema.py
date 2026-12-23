"""HR invitation lifecycle; only Company Admin may issue, revoke or resend.""" 
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field
from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString


class HRInviteRequest(BaseRequest):
    email: EmailStr


class HRAcceptInviteRequest(BaseRequest):
    token: str = Field(min_length=32, max_length=256)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=12, max_length=1024)


class HRInviteResponse(BaseResponse):
    status: Literal["invited"] = "invited"
    message: str = "HR invitation sent."


class HRActivationResponse(BaseResponse):
    status: Literal["activated"] = "activated"
    message: str = "HR account activated. Log in using your email and password."
    tenant_id: ObjectIdString


class HRInvitationInfo(BaseResponse):
    invitation_id: ObjectIdString
    email: EmailStr
    status: Literal["pending", "accepted", "revoked", "expired"]
    expires_at: datetime
    created_at: datetime


class HRInvitationActionResponse(BaseResponse):
    invitation_id: ObjectIdString
    status: Literal["revoked", "invited"]
