"""Evidence-referenced, non-decisional panel contracts."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class Finding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: str = Field(min_length=2, max_length=64)
    detail: str = Field(min_length=1, max_length=500)
    source: Literal["job", "assessment", "interview", "system"]
    reference_id: str | None = None

class EvaluatorReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    evaluator: Literal["technical", "collaboration", "skeptical"]
    status: Literal["evidence_available", "insufficient_evidence", "review_required"]
    findings: list[Finding] = Field(default_factory=list)

class PanelReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application_id: str
    job_id: str
    technical: EvaluatorReport
    collaboration: EvaluatorReport
    skeptical: EvaluatorReport
    review_required: bool
    unresolved_questions: list[str]
    moderator_summary: str
    advisory_only: bool = True

class PanelEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")
    application_id: str
    job_id: str
    required_skills: list[str] = Field(default_factory=list)
    assessment_scores: list[tuple[str, int, int]] = Field(default_factory=list)
    completed_interviews: int = 0
    # Candidate-authored structured teamwork answers are not yet stored.
    verified_collaboration_examples: list[str] = Field(default_factory=list)
