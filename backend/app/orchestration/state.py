"""Versioned, JSON-serializable contracts for orchestration boundaries."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field


class AgentName(StrEnum):
    RESUME_PROCESSING = "resume_processing"
    CANDIDATE_SELECTION = "candidate_selection"
    BIAS_AUDIT = "bias_audit"
    QUESTIONNAIRE_PREPARATION = "questionnaire_preparation"
    DEBATE_PANEL = "debate_panel"
    PREDICTIVE_SUCCESS = "predictive_success"
    CAREER_COACH = "career_coach"
    INTERVIEW_ASSISTANT = "interview_assistant"
    JOB_INTELLIGENCE = "job_intelligence"
    KNOWLEDGE_ASSISTANT = "knowledge_assistant"
    RESUME_INTELLIGENCE = "resume_intelligence"
    JOB_DESCRIPTION_GENERATOR = "job_description_generator"


class AgentRequest(BaseModel):
    """A service-supplied request, never trusted directly from a public API."""
    model_config = ConfigDict(extra="forbid")
    version: Literal[1] = 1
    agent: AgentName
    correlation_id: str = Field(min_length=1, max_length=128)
    tenant_id: str = Field(min_length=1, max_length=128)
    payload: dict[str, Any] = Field(default_factory=dict)


class AgentResult(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: Literal[1] = 1
    agent: AgentName
    correlation_id: str
    status: Literal["completed", "failed"]
    output: dict[str, Any] = Field(default_factory=dict)
    error_code: str | None = None


class ExecutionEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent: str
    status: Literal["completed", "failed"]
    duration_ms: int = Field(ge=0)
    attempts: int = Field(default=1, ge=1, le=3)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    error_code: str | None = None


class ApprovalDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approved: bool
    reviewer_id: str = Field(min_length=1, max_length=128)
    note: str = Field(default="", max_length=1000)
