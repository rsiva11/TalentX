"""Candidate resume builder with structured editable sections and template choices.""" 
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, HttpUrl, field_validator

from app.schemas.common_schema import BaseRequest, BaseResponse, ObjectIdString

TemplateId = Literal["corporate_classic", "modern_professional", "technical_impact"]


class ResumeExperience(BaseRequest):
    role: str = Field(min_length=2, max_length=120)
    company: str = Field(min_length=2, max_length=120)
    dates: str = Field(max_length=100)
    bullets: list[str] = Field(default_factory=list, max_length=12)


class ResumeEducation(BaseRequest):
    degree: str = Field(min_length=2, max_length=150)
    institution: str = Field(min_length=2, max_length=160)
    dates: str = Field(max_length=100)


class ResumeProject(BaseRequest):
    title: str = Field(min_length=2, max_length=160)
    details: str = Field(max_length=1000)


class ResumeBuilderContent(BaseRequest):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(min_length=7, max_length=32)
    location: str = Field(default="", max_length=160)
    linkedin: str = Field(default="", max_length=200)
    summary: str = Field(default="", max_length=2000)
    skills: list[str] = Field(default_factory=list, max_length=40)
    experience: list[ResumeExperience] = Field(default_factory=list, max_length=20)
    education: list[ResumeEducation] = Field(default_factory=list, max_length=10)
    projects: list[ResumeProject] = Field(default_factory=list, max_length=20)

    @field_validator("skills")
    @classmethod
    def clean_skills(cls, values: list[str]) -> list[str]:
        values = [v.strip() for v in values]
        if any(not v or len(v) > 80 for v in values):
            raise ValueError("Each skill must contain 1-80 characters")
        return values


class ResumeDraftSave(BaseRequest):
    template_id: TemplateId
    content: ResumeBuilderContent
    source_resume_id: ObjectIdString | None = None


class ResumeDraftResponse(BaseResponse):
    id: ObjectIdString = Field(validation_alias="_id")
    template_id: TemplateId
    content: ResumeBuilderContent
    source_resume_id: ObjectIdString | None = None
    created_at: datetime
    updated_at: datetime


class ResumeTemplateResponse(BaseResponse):
    id: TemplateId
    name: str
    description: str
    suitable_for: str
