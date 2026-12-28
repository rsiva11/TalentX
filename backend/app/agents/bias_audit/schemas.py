"""Evidence and counterfactual audit results; not a demographic fairness certification."""
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.agents.candidate_selection.schemas import MatchPreview


class AuditFinding(BaseModel):
    model_config = ConfigDict(extra="forbid")
    code: Literal[
        "ungrounded_skills", "score_sensitivity", "missing_job_criteria",
        "related_skill_assumptions", "semantic_index_unverified",
    ]
    severity: Literal["info", "review_required"]
    detail: str = Field(min_length=1, max_length=300)


class BiasAuditReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job_id: str
    resume_id: str
    baseline: MatchPreview
    evidence_only_score: float = Field(ge=0, le=1)
    score_delta: float = Field(ge=0, le=1)
    review_required: bool
    findings: list[AuditFinding]
    assessment: Literal["requires_human_review", "limited_checks_passed"]
    disclaimer: str = (
        "This checks evidence and score sensitivity, not demographic fairness. "
        "No hiring decision should be made from this report alone."
    )
