"""Public candidate onboarding contracts. No role or tenant assignment in input."""
from typing import Literal

from pydantic import EmailStr, Field, StringConstraints, field_validator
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
from app.schemas.common_schema import DocumentResponse, ObjectIdString

ProfileHeadline = Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)]
ProfileSummary = Annotated[str, StringConstraints(strip_whitespace=True, max_length=4000)]
ProfileLocation = Annotated[str, StringConstraints(strip_whitespace=True, max_length=160)]



Bio = Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]


class CandidateEducation(BaseRequest):
    institution: str = Field(min_length=2, max_length=160)
    qualification: str = Field(min_length=2, max_length=160)
    field_of_study: str = Field(default="", max_length=160)
    start_date: str = Field(default="", max_length=20)
    end_date: str = Field(default="", max_length=20)
    description: str = Field(default="", max_length=1000)


class CandidateExperience(BaseRequest):
    company: str = Field(min_length=2, max_length=160)
    job_title: str = Field(min_length=2, max_length=160)
    start_date: str = Field(default="", max_length=20)
    end_date: str = Field(default="", max_length=20)
    is_current: bool = False
    description: str = Field(default="", max_length=2000)


class CandidateProfileFields(BaseRequest):
    headline: ProfileHeadline = ""
    summary: ProfileSummary = ""
    bio: Bio = ""
    location: ProfileLocation = ""
    open_to_work: bool = True
    skills: list[str] = Field(default_factory=list, max_length=50)
    education: list[CandidateEducation] = Field(default_factory=list, max_length=20)
    experience: list[CandidateExperience] = Field(default_factory=list, max_length=30)

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, value: list[str]) -> list[str]:
        items = [item.strip() for item in value]
        if any(not item or len(item) > 80 for item in items):
            raise ValueError("Each skill must contain 1 to 80 characters")
        if len(set(item.casefold() for item in items)) != len(items):
            raise ValueError("Duplicate skills are not allowed")
        return items


class CandidateProfileCreate(CandidateProfileFields):
    pass


class CandidateProfileUpdate(BaseRequest):
    headline: ProfileHeadline | None = None
    summary: ProfileSummary | None = None
    bio: Bio | None = None
    location: ProfileLocation | None = None
    open_to_work: bool | None = None
    skills: list[str] | None = Field(default=None, max_length=50)
    education: list[CandidateEducation] | None = Field(default=None, max_length=20)
    experience: list[CandidateExperience] | None = Field(default=None, max_length=30)

    @field_validator("skills")
    @classmethod
    def normalize_skills(cls, value: list[str] | None) -> list[str] | None:
        return CandidateProfileFields.normalize_skills(value) if value is not None else None


class CandidateProfileResponse(DocumentResponse):
    headline: ProfileHeadline = ""
    summary: ProfileSummary = ""
    bio: Bio = ""
    location: ProfileLocation = ""
    open_to_work: bool = True
    skills: list[str] = Field(default_factory=list)
    education: list[CandidateEducation] = Field(default_factory=list)
    experience: list[CandidateExperience] = Field(default_factory=list)
    profile_picture_id: ObjectIdString | None = None
