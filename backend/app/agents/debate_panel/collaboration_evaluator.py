"""Never infer interpersonal traits from resume, interview rating, or absence."""
from app.agents.debate_panel.schemas import EvaluatorReport, Finding, PanelEvidence

def evaluate_collaboration(evidence: PanelEvidence) -> EvaluatorReport:
    # The existing interview feedback contains recruiter-authored notes, not a
    # candidate-authored structured teamwork answer or a validated rubric.
    return EvaluatorReport(
        evaluator="collaboration", status="insufficient_evidence",
        findings=[Finding(
            code="no_verified_collaboration_evidence", source="interview",
            detail="No structured, verified candidate collaboration response or rubric is available. "
                   "Do not infer teamwork or personality from interview metadata.",
        )],
    )
