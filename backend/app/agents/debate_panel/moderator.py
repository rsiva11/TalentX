"""Summarize disagreements without an algorithmic selection recommendation."""
from app.agents.debate_panel.schemas import EvaluatorReport, PanelReport

def moderate(application_id: str, job_id: str, technical: EvaluatorReport,
             collaboration: EvaluatorReport, skeptical: EvaluatorReport) -> PanelReport:
    open_questions = [
        finding.detail for finding in skeptical.findings
        if finding.code.startswith("unresolved_")
    ]
    return PanelReport(
        application_id=application_id, job_id=job_id,
        technical=technical, collaboration=collaboration, skeptical=skeptical,
        review_required=True, unresolved_questions=open_questions,
        moderator_summary=(
            "Job-related evidence reviewed. Human HR review is mandatory. "
            "The panel does not rank, shortlist, reject, or recommend hiring a candidate."
        ),
    )
