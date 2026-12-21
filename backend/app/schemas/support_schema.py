"""Candidate helpdesk and platform supporter onboarding contracts."""
from typing import Literal
from pydantic import EmailStr, Field
from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString

class SupporterInviteRequest(BaseRequest):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=120)

class SupporterActivateRequest(BaseRequest):
    token: str = Field(min_length=32, max_length=256)
    password: str = Field(min_length=12, max_length=1024)

class SupportQueryCreate(BaseRequest):
    subject: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=5, max_length=4000)

class SupportReplyRequest(BaseRequest):
    message: str = Field(min_length=1, max_length=4000)

class SupporterInviteResponse(BaseResponse):
    status: Literal["invited"] = "invited"

class SupporterActivateResponse(BaseResponse):
    status: Literal["activated"] = "activated"

class SupportTicketResponse(BaseResponse):
    ticket_id: ObjectIdString
    status: Literal["open", "answered"]
    subject: str
    message: str
    reply: str | None = None

class SupportQueueItem(SupportTicketResponse):
    candidate_id: ObjectIdString
