"""Candidate-only, job-related skill development advice."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class SkillGap(BaseModel):
    model_config = ConfigDict(extra="forbid")
    required_skill: str = Field(min_length=1, max_length=80)
    relationship: Literal["direct", "related", "missing"]
    evidenced_skill: str | None = None
    guidance: str = Field(min_length=1, max_length=400)


class LearningAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    skill: str = Field(min_length=1, max_length=80)
    priority: Literal["high", "medium"]
    activity: str = Field(min_length=1, max_length=400)
    evidence_of_progress: str = Field(min_length=1, max_length=300)


class CareerPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_id: str
    resume_id: str
    job_title: str
    demonstrated_skills: list[str] = Field(default_factory=list)
    skill_gaps: list[SkillGap] = Field(default_factory=list)
    actions: list[LearningAction] = Field(default_factory=list)
    coverage: float = Field(ge=0, le=1)
    advisory_only: bool = True
    notice: str = (
        "This plan compares resume evidence with job requirements. "
        "Missing evidence does not prove lack of ability, and this is not a hiring decision."
    )
