"""Bounded LangGraph workflow: technical -> collaboration -> skeptic -> moderator."""
from functools import lru_cache
from typing import TypedDict

from app.agents.debate_panel.schemas import PanelEvidence, PanelReport, EvaluatorReport
from app.agents.debate_panel.technical_evaluator import evaluate_technical
from app.agents.debate_panel.collaboration_evaluator import evaluate_collaboration
from app.agents.debate_panel.skeptical_auditor import audit_reports
from app.agents.debate_panel.moderator import moderate


class DebateState(TypedDict, total=False):
    evidence: PanelEvidence
    technical: EvaluatorReport
    collaboration: EvaluatorReport
    skeptical: EvaluatorReport
    report: PanelReport


@lru_cache(maxsize=1)
def panel_workflow():
    from langgraph.graph import END, START, StateGraph
    builder = StateGraph(DebateState)
    builder.add_node("technical", lambda s: {"technical": evaluate_technical(s["evidence"])})
    builder.add_node("collaboration", lambda s: {"collaboration": evaluate_collaboration(s["evidence"])})
    builder.add_node("skeptical", lambda s: {"skeptical": audit_reports(s["technical"], s["collaboration"])})
    builder.add_node("moderator", lambda s: {"report": moderate(
        s["evidence"].application_id, s["evidence"].job_id,
        s["technical"], s["collaboration"], s["skeptical"])})
    builder.add_edge(START, "technical")
    builder.add_edge("technical", "collaboration")
    builder.add_edge("collaboration", "skeptical")
    builder.add_edge("skeptical", "moderator")
    builder.add_edge("moderator", END)
    return builder.compile()


async def run_debate(evidence: PanelEvidence) -> PanelReport:
    output = await panel_workflow().ainvoke({"evidence": evidence})
    return output["report"]
