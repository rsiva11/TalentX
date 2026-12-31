"""Evidence-only LangGraph panel. Parallel independent evaluators, then moderator.

No hiring verdict is emitted. Human acknowledgment is mandatory and persisted
through LangGraph's durable interrupt/resume mechanism.
"""
from __future__ import annotations

import operator
import time
from datetime import datetime, timezone
from typing import Annotated, Awaitable, Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app.agents.debate_panel.collaboration_evaluator import evaluate_collaboration
from app.agents.debate_panel.moderator import moderate
from app.agents.debate_panel.schemas import EvaluatorReport, PanelEvidence
from app.agents.debate_panel.skeptical_auditor import audit_reports
from app.agents.debate_panel.technical_evaluator import evaluate_technical
from app.guardrails.agents.agent_budget_guard import MAX_RESULT_BYTES, validate_state
from app.guardrails.agents.agent_memory_guard import reject_credential_fields
from app.orchestration.cancellation import WorkflowCancellationRequested
from app.orchestration.state import ApprovalDecision


class RecruitmentState(TypedDict, total=False):
    evidence: dict
    technical: dict
    collaboration: dict
    skeptical: dict
    report: dict
    review: dict
    status: str
    events: Annotated[list[dict], operator.add]


def build_recruitment_graph(*, checkpointer, should_cancel: Callable[[], Awaitable[bool]] | None = None):
    if checkpointer is None:
        raise ValueError("Durable checkpointer is mandatory for human approval")
    builder = StateGraph(RecruitmentState)

    async def check_cancelled():
        if should_cancel is not None and await should_cancel():
            raise WorkflowCancellationRequested("Workflow cancellation requested")

    def complete(node: str, data: dict, started: float) -> dict:
        validate_state(data, max_bytes=MAX_RESULT_BYTES)
        reject_credential_fields(data)
        return {**data, "events": [{
            "agent": node, "status": "completed",
            "duration_ms": max(0, int((time.monotonic() - started) * 1000)),
            "attempts": 1,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }]}

    async def technical(state: RecruitmentState):
        await check_cancelled()
        started = time.monotonic()
        validate_state(state["evidence"])
        reject_credential_fields(state["evidence"])
        data = PanelEvidence.model_validate(state["evidence"])
        return complete("technical_evaluator", {
            "technical": evaluate_technical(data).model_dump(mode="json"),
        }, started)

    async def collaboration(state: RecruitmentState):
        await check_cancelled()
        started = time.monotonic()
        data = PanelEvidence.model_validate(state["evidence"])
        return complete("collaboration_evaluator", {
            "collaboration": evaluate_collaboration(data).model_dump(mode="json"),
        }, started)

    async def skeptical(state: RecruitmentState):
        await check_cancelled()
        started = time.monotonic()
        return complete("skeptical_auditor", {"skeptical": audit_reports(
            EvaluatorReport.model_validate(state["technical"]),
            EvaluatorReport.model_validate(state["collaboration"]),
        ).model_dump(mode="json")}, started)

    async def moderator(state: RecruitmentState):
        await check_cancelled()
        started = time.monotonic()
        data = PanelEvidence.model_validate(state["evidence"])
        report = moderate(
            data.application_id, data.job_id,
            EvaluatorReport.model_validate(state["technical"]),
            EvaluatorReport.model_validate(state["collaboration"]),
            EvaluatorReport.model_validate(state["skeptical"]),
        )
        return complete("moderator", {"report": report.model_dump(mode="json")}, started)

    async def human_review(state: RecruitmentState):
        await check_cancelled()
        response = interrupt({
            "kind": "recruiter_acknowledgment",
            "application_id": state["evidence"]["application_id"],
            "advisory_only": True,
            "fairness_review_required": True,
            "message": "Human recruiter must review evidence, job relevance and fairness findings. This is not a hiring decision.",
        })
        started = time.monotonic()
        decision = ApprovalDecision.model_validate(response)
        return complete("human_review", {
            "review": decision.model_dump(mode="json"),
            "status": "acknowledged" if decision.approved else "review_declined",
        }, started)

    builder.add_node("technical_evaluator", technical)
    builder.add_node("collaboration_evaluator", collaboration)
    builder.add_node("skeptical_auditor", skeptical)
    builder.add_node("moderator", moderator)
    builder.add_node("human_review", human_review)
    builder.add_edge(START, "technical_evaluator")
    builder.add_edge(START, "collaboration_evaluator")
    builder.add_edge(["technical_evaluator", "collaboration_evaluator"], "skeptical_auditor")
    builder.add_edge("skeptical_auditor", "moderator")
    builder.add_edge("moderator", "human_review")
    builder.add_edge("human_review", END)
    return builder.compile(checkpointer=checkpointer)
