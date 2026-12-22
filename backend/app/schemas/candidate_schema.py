"""Public candidate onboarding contracts. No role or tenant assignment in input."""
from typing import Literal

from pydantic import EmailStr, Field, StringConstraints
from typing import Annotated

from app.schemas.common_schema import BaseRequest, BaseResponse


class CandidateRegistrationRequest(BaseRequest):
    email: EmailStr
    full_name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
    password: str = Field(min_length=12, max_length=1024)


class CandidateVerifyOTPRequest(BaseRequest):
    email: EmailStr
    otp: str = Field(pattern=r"^[0-9]{6}$")


class CandidateRegistrationStatus(BaseResponse):
    status: Literal["verification_pending"] = "verification_pending"
    message: str = "If this address is eligible, a verification code has been sent."


class CandidateActivationStatus(BaseResponse):
    status: Literal["activated"] = "activated"
    message: str = "Email verified. Your account is active; log in to continue."


# Profile fields are separate from authentication and account identity.
from app.schemas.common_schema import DocumentResponse

ProfileHeadline = Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)]
ProfileSummary = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]
ProfileLocation = Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)]


class CandidateProfileCreate(BaseRequest):
    headline: ProfileHeadline = ""
    summary: ProfileSummary = ""
    location: ProfileLocation = ""
    open_to_work: bool = True


class CandidateProfileUpdate(BaseRequest):
    headline: ProfileHeadline = ""
    summary: ProfileSummary = ""
    location: ProfileLocation = ""
    open_to_work: bool = True


class CandidateProfileResponse(DocumentResponse):
    headline: ProfileHeadline
    summary: ProfileSummary
    location: ProfileLocation
    open_to_work: bool
