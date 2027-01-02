"""Four distinct evaluator functions; orchestration lives in debate_graph."""
from app.agents.debate_panel.schemas import PanelEvidence, PanelReport
from app.agents.debate_panel.technical_evaluator import evaluate_technical
from app.agents.debate_panel.collaboration_evaluator import evaluate_collaboration
from app.agents.debate_panel.skeptical_auditor import audit_reports
from app.agents.debate_panel.moderator import moderate

from app.observability.agent_metrics import monitor_agent


@monitor_agent("debate_panel")
def evaluate_panel(evidence: PanelEvidence) -> PanelReport:
    technical = evaluate_technical(evidence)
    collaboration = evaluate_collaboration(evidence)
    skeptical = audit_reports(technical, collaboration)
    return moderate(evidence.application_id, evidence.job_id,
                    technical, collaboration, skeptical)
