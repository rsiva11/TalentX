"""Challenge missing evidence and unsupported hiring conclusions."""
from app.agents.debate_panel.schemas import EvaluatorReport, Finding

def audit_reports(technical: EvaluatorReport,
                  collaboration: EvaluatorReport) -> EvaluatorReport:
    findings = []
    for report in (technical, collaboration):
        if report.status != "evidence_available":
            findings.append(Finding(
                code="unresolved_" + report.evaluator, source="system",
                detail=f"{report.evaluator.capitalize()} evaluation lacks sufficient verified evidence.",
            ))
    if not findings:
        findings.append(Finding(
            code="human_review_still_required", source="system",
            detail="Available evidence is limited; HR must independently assess job relevance and fairness.",
        ))
    return EvaluatorReport(evaluator="skeptical", status="review_required", findings=findings)
