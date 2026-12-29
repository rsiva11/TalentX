"""Authorized production adapters for all twelve Phase 7 agents.

Only internal services may create this registry. Access tokens are captured in
memory, never placed in LangGraph state or checkpoints. Every operation calls
the existing domain service, preserving its RBAC and ownership checks.
"""
from __future__ import annotations

from bson import ObjectId
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict

from app.agents.interview_assistant.schemas import MockInterviewStart
from app.agents.job_description_generator.schemas import JobDescriptionGenerateRequest
from app.agents.predictive_success.schemas import SyntheticExperimentRequest
from app.agents.questionnaire_preparation.schemas import QuestionGenerationRequest
from app.agents.resume_intelligence.schemas import ResumeChatRequest
from app.orchestration.graph_registry import AgentRegistry
from app.orchestration.state import AgentName, AgentRequest, AgentResult
from app.agents.knowledge_assistant.schemas import KnowledgeQuestion
from app.services.assessment_service import AssessmentService
from app.services.bias_audit_service import BiasAuditService
from app.services.candidate_selection_service import CandidateSelectionService
from app.services.career_coach_service import CareerCoachService
from app.services.evaluation_service import EvaluationService
from app.services.job_description_service import JobDescriptionService
from app.services.job_intelligence_service import JobIntelligenceService
from app.services.knowledge_service import KnowledgeService
from app.services.mock_interview_service import MockInterviewService
from app.services.predictive_success_service import PredictiveSuccessService
from app.services.resume_intelligence_service import ResumeIntelligenceService
from app.services.resume_service import ResumeService


class Identifiers(BaseModel):
    model_config = ConfigDict(extra="forbid")
    resume_id: str | None = None
    job_id: str | None = None
    application_id: str | None = None


def object_id(value: str | None, label: str) -> ObjectId:
    if value is None or not ObjectId.is_valid(value):
        raise ValueError(f"{label} must be a valid identifier")
    return ObjectId(value)


def _response(request: AgentRequest, value) -> AgentResult:
    return AgentResult(
        agent=request.agent, correlation_id=request.correlation_id,
        status="completed", output={"data": jsonable_encoder(value)},
    )


def build_service_registry(db, access_token: str, tenant_id: ObjectId) -> AgentRegistry:
    """Bind actor credentials without adding them to graph/checkpoint state."""
    if not access_token or not ObjectId.is_valid(str(tenant_id)):
        raise ValueError("Authenticated actor and tenant context required")

    async def resume_processing(req):
        ids = Identifiers.model_validate(req.payload)
        return _response(req, await ResumeService(db).process(
            access_token, object_id(ids.resume_id, "resume_id"),
        ))

    async def candidate_selection(req):
        ids = Identifiers.model_validate(req.payload)
        return _response(req, await CandidateSelectionService(db).preview(
            access_token, object_id(ids.resume_id, "resume_id"),
            object_id(ids.job_id, "job_id"),
        ))

    async def bias_audit(req):
        ids = Identifiers.model_validate(req.payload)
        return _response(req, await BiasAuditService(db).audit(
            access_token, object_id(ids.resume_id, "resume_id"),
            object_id(ids.job_id, "job_id"),
        ))

    async def questionnaire(req):
        body = QuestionGenerationRequest.model_validate(req.payload)
        return _response(req, await AssessmentService(db).generate_draft(
            access_token, tenant_id, body,
        ))

    async def debate(req):
        ids = Identifiers.model_validate(req.payload)
        return _response(req, await EvaluationService(db).panel(
            access_token, tenant_id, object_id(ids.application_id, "application_id"),
        ))

    async def predictive(req):
        body = SyntheticExperimentRequest.model_validate(req.payload)
        return _response(req, await PredictiveSuccessService(db).experiment(access_token, body))

    async def career(req):
        ids = Identifiers.model_validate(req.payload)
        return _response(req, await CareerCoachService(db).plan(
            access_token, object_id(ids.resume_id, "resume_id"),
            object_id(ids.job_id, "job_id"),
        ))

    async def interview(req):
        body = MockInterviewStart.model_validate(req.payload)
        return _response(req, await MockInterviewService(db).start(access_token, body))

    async def job_intelligence(req):
        ids = Identifiers.model_validate(req.payload)
        return _response(req, await JobIntelligenceService(db).analyze_organization_job(
            access_token, tenant_id, object_id(ids.job_id, "job_id"),
        ))

    async def knowledge(req):
        body = KnowledgeQuestion.model_validate(req.payload)
        return _response(req, await KnowledgeService(db).ask(access_token, body))

    async def resume_intelligence(req):
        payload = dict(req.payload)
        resume_id = object_id(payload.pop("resume_id", None), "resume_id")
        body = ResumeChatRequest.model_validate(payload)
        return _response(req, await ResumeIntelligenceService(db).chat(
            access_token, resume_id, body,
        ))

    async def job_description(req):
        body = JobDescriptionGenerateRequest.model_validate(req.payload)
        return _response(req, await JobDescriptionService(db).generate(
            access_token, tenant_id, body,
        ))

    return AgentRegistry({
        AgentName.RESUME_PROCESSING: resume_processing,
        AgentName.CANDIDATE_SELECTION: candidate_selection,
        AgentName.BIAS_AUDIT: bias_audit,
        AgentName.QUESTIONNAIRE_PREPARATION: questionnaire,
        AgentName.DEBATE_PANEL: debate,
        AgentName.PREDICTIVE_SUCCESS: predictive,
        AgentName.CAREER_COACH: career,
        AgentName.INTERVIEW_ASSISTANT: interview,
        AgentName.JOB_INTELLIGENCE: job_intelligence,
        AgentName.KNOWLEDGE_ASSISTANT: knowledge,
        AgentName.RESUME_INTELLIGENCE: resume_intelligence,
        AgentName.JOB_DESCRIPTION_GENERATOR: job_description,
    }, tenant_id=str(tenant_id))
