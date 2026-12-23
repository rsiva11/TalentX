"""Explainable ATS heuristic results, not recruiter or employer decisions."""
from datetime import datetime
 
from pydantic import Field

from app.schemas.common_schema import BaseResponse, ObjectIdString


class ATSSuggestion(BaseResponse):
    area: str
    priority: str
    message: str


class ATSResult(BaseResponse):
    resume_id: ObjectIdString
    score: int = Field(ge=0, le=100)
    score_type: str = "heuristic_ats_readiness"
    job_id: ObjectIdString | None = None
    checks: dict[str, int]
    matched_skills: list[str]
    missing_skills: list[str]
    suggestions: list[ATSSuggestion]
    builder_path: str
    analyzed_at: datetime
    disclaimer: str = "Indicative formatting/content checklist only; not an employer ATS score or hiring prediction."
