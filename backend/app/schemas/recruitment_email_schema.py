"""Human-reviewed recruitment email contracts; no caller-supplied recipients."""
from datetime import datetime
from enum import StrEnum

from pydantic import Field, model_validator

from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString


class EmailKind(StrEnum):
    ASSESSMENT = "assessment_invitation"
    APPLICATION = "application_status"
    OFFER = "offer_letter"
    INTERVIEW = "interview_reminder"


class EmailDraft(BaseRequest):
    kind: EmailKind
    application_id: ObjectIdString
    resource_id: ObjectIdString | None = None
    offer_text: str | None = Field(default=None, min_length=20, max_length=8000)

    @model_validator(mode="after")
    def validate_kind(self):
        if (self.kind == EmailKind.APPLICATION) != (self.resource_id is None):
            raise ValueError("A resource identifier is required except for application status")
        if (self.kind == EmailKind.OFFER) != (self.offer_text is not None):
            raise ValueError("Only offer letters accept human-authored offer text")
        if self.offer_text is not None and not self.offer_text.strip():
            raise ValueError("Offer text must not be blank")
        return self


class EmailApproval(BaseRequest):
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")


class EmailHistory(BaseResponse):
    id: ObjectIdString
    tenant_id: ObjectIdString
    application_id: ObjectIdString
    kind: EmailKind
    status: str
    content_hash: str
    attempts: int
    created_at: datetime
    updated_at: datetime
    accepted_at: datetime | None = None
    hr_approved_by: ObjectIdString | None = None
    admin_approved_by: ObjectIdString | None = None


class EmailPreview(EmailHistory):
    recipient: str
    subject: str
    body: str
