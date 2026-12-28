"""Only verified MCQ scores and job skills; no inferred candidate proficiency."""
from app.agents.debate_panel.schemas import EvaluatorReport, Finding, PanelEvidence

def evaluate_technical(evidence: PanelEvidence) -> EvaluatorReport:
    findings = []
    if evidence.required_skills:
        findings.append(Finding(
            code="job_requirements", source="job",
            detail="Required skills: " + ", ".join(evidence.required_skills)[:400],
            reference_id=evidence.job_id,
        ))
    else:
        findings.append(Finding(
            code="no_job_skills", source="job",
            detail="Job lacks explicit required skills; technical fit cannot be assessed.",
            reference_id=evidence.job_id,
        ))
    for assessment_id, score, total in evidence.assessment_scores:
        findings.append(Finding(
            code="verified_mcq_result", source="assessment",
            detail=f"Recorded assessment result: {score}/{total} points. "
                   "This does not establish proficiency across all job skills.",
            reference_id=assessment_id,
        ))
    status = "evidence_available" if evidence.assessment_scores and evidence.required_skills else "insufficient_evidence"
    return EvaluatorReport(evaluator="technical", status=status, findings=findings)
