"""Typed job-to-resume match preview; advisory, never a hiring verdict."""
from pydantic import BaseModel, ConfigDict, Field


class SkillMatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    required_skill: str
    matched_skill: str | None = None
    relationship: str = "missing"


class MatchPreview(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_id: str
    resume_id: str
    semantic_score: float = Field(ge=0, le=1)
    graph_score: float = Field(ge=0, le=1)
    combined_score: float = Field(ge=0, le=1)
    matches: list[SkillMatch]
    missing_skills: list[str]
    advisory_only: bool = True
    explanation: str = "Skill-based preview only; no automated employment decision."
