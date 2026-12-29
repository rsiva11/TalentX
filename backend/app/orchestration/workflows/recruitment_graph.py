"""Evidence-only LangGraph panel. Parallel independent evaluators, then moderator.

No hiring verdict is emitted. Human acknowledgment is mandatory and persisted
through LangGraph's durable interrupt/resume mechanism.
"""
from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app.agents.debate_panel.collaboration_evaluator import evaluate_collaboration
from app.agents.debate_panel.moderator import moderate
from app.agents.debate_panel.schemas import EvaluatorReport, PanelEvidence
from app.agents.debate_panel.skeptical_auditor import audit_reports
from app.agents.debate_panel.technical_evaluator import evaluate_technical
from app.orchestration.state import ApprovalDecision


class RecruitmentState(TypedDict, total=False):
    evidence: dict
    technical: dict
    collaboration: dict
    skeptical: dict
    report: dict
    review: dict
    status: str


def build_recruitment_graph(*, checkpointer):
    if checkpointer is None:
        raise ValueError("Durable checkpointer is mandatory for human approval")
    builder = StateGraph(RecruitmentState)

    def technical(state: RecruitmentState):
        data = PanelEvidence.model_validate(state["evidence"])
        return {"technical": evaluate_technical(data).model_dump(mode="json")}

    def collaboration(state: RecruitmentState):
        data = PanelEvidence.model_validate(state["evidence"])
        return {"collaboration": evaluate_collaboration(data).model_dump(mode="json")}

    def skeptical(state: RecruitmentState):
        return {"skeptical": audit_reports(
            EvaluatorReport.model_validate(state["technical"]),
            EvaluatorReport.model_validate(state["collaboration"]),
        ).model_dump(mode="json")}

    def moderator(state: RecruitmentState):
        data = PanelEvidence.model_validate(state["evidence"])
        report = moderate(
            data.application_id, data.job_id,
            EvaluatorReport.model_validate(state["technical"]),
            EvaluatorReport.model_validate(state["collaboration"]),
            EvaluatorReport.model_validate(state["skeptical"]),
        )
        return {"report": report.model_dump(mode="json")}

    def human_review(state: RecruitmentState):
        response = interrupt({
            "kind": "recruiter_acknowledgment",
            "application_id": state["evidence"]["application_id"],
            "advisory_only": True,
            "message": "Human recruiter must review evidence. This is not a hiring decision.",
        })
        decision = ApprovalDecision.model_validate(response)
        return {
            "review": decision.model_dump(mode="json"),
            "status": "acknowledged" if decision.approved else "review_declined",
        }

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
