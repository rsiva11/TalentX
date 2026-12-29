"""Candidate-only advisory result; never a selection or hiring recommendation."""
from pydantic import BaseModel, ConfigDict

from app.agents.bias_audit.schemas import BiasAuditReport
from app.agents.candidate_selection.schemas import MatchPreview
from app.agents.career_coach.schemas import CareerPlan


class CandidateAdvisoryReport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    match: MatchPreview
    career_plan: CareerPlan
    bias_audit: BiasAuditReport
    advisory_only: bool = True
