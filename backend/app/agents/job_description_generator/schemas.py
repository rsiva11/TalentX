"""Validated HR input and structured LLM proposals; generation never publishes."""
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.schemas.common_schema import BaseRequest
from app.schemas.job_schema import EmploymentType, WorkMode, JobCreate


class JobDescriptionGenerateRequest(BaseRequest):
    role: str = Field(min_length=3, max_length=160)
    salary_lpa_min: float = Field(gt=0, le=1000)
    salary_lpa_max: float = Field(gt=0, le=1000)
    experience_min_years: int = Field(ge=0, le=60)
    experience_max_years: int = Field(ge=0, le=60)
    location: str = Field(min_length=2, max_length=160)
    employment_type: EmploymentType
    work_mode: WorkMode
    mandatory_skills: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("role", "location")
    @classmethod
    def clean(cls, value):
        return value.strip()

    @field_validator("mandatory_skills")
    @classmethod
    def validate_skills(cls, values):
        cleaned = [value.strip() for value in values]
        if any(not value or len(value) > 80 for value in cleaned):
            raise ValueError("Skills must be 1–80 characters")
        if len({value.casefold() for value in cleaned}) != len(cleaned):
            raise ValueError("Duplicate skills")
        return cleaned

    @model_validator(mode="after")
    def ranges(self):
        if self.salary_lpa_max < self.salary_lpa_min:
            raise ValueError("Maximum LPA must be at least minimum LPA")
        if self.experience_max_years < self.experience_min_years:
            raise ValueError("Maximum experience must be at least minimum experience")
        return self


class GeneratedJobContent(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    overview: str = Field(min_length=40, max_length=1200)
    responsibilities: list[str] = Field(min_length=2, max_length=8)
    suggested_skills: list[str] = Field(default_factory=list, max_length=20)
    preferred_skills: list[str] = Field(default_factory=list, max_length=12)
    suggested_qualifications: list[str] = Field(default_factory=list, max_length=6)

    @model_validator(mode="after")
    def validate_items(self):
        for item in (self.responsibilities + self.suggested_skills
                     + self.preferred_skills + self.suggested_qualifications):
            if not item.strip() or len(item) > 240:
                raise ValueError("Generated list entries must be 1–240 characters")
        return self


class GeneratedJobPreview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    draft: JobCreate
    responsibilities: list[str]
    preferred_skills: list[str]
    suggested_qualifications: list[str]
    review_required: bool = True
    notice: str = (
        "AI-generated editable preview; not saved or published. HR must verify "
        "all requirements, qualifications, and compensation before creating a job draft."
    )
