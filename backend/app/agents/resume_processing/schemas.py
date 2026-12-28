"""Strict evidence-only resume extraction contracts."""
from pydantic import BaseModel, ConfigDict, Field


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    quote: str = Field(min_length=1, max_length=500)


class ResumeProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    name: Evidence | None = None
    email: Evidence | None = None
    phone: Evidence | None = None
    skills: list[Evidence] = Field(default_factory=list, max_length=80)
    experience: list[Evidence] = Field(default_factory=list, max_length=30)
    education: list[Evidence] = Field(default_factory=list, max_length=30)
    summary: Evidence | None = None
