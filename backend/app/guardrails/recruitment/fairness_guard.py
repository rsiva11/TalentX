"""Pure evidence-only counterfactual of job-match scoring.

Does not infer protected traits or claim to assess demographic fairness.
"""
from app.agents.bias_audit.prompts import SCORE_DELTA_REVIEW_THRESHOLD
from app.agents.bias_audit.schemas import AuditFinding, BiasAuditReport
from app.agents.candidate_selection.schemas import MatchPreview
from app.engines.matching_engine import score_match


def audit_match_evidence(baseline: MatchPreview, required_skills: list[str],
                         extracted_skills: list[str], resume_text: str) -> BiasAuditReport:
    # Remove unsupported skill claims; never introduce inferred demographic fields.
    supported = [skill for skill in extracted_skills if skill.strip() and skill in resume_text]
    ungrounded = len(supported) != len(extracted_skills)
    # Hold the semantic score fixed: existing vectors may also contain unsupported
    # extracted skills, so their independent correctness is NOT certified here.
    counterfactual = score_match(
        baseline.job_id, baseline.resume_id, required_skills, supported,
        baseline.semantic_score,
    )
    delta = round(abs(baseline.combined_score - counterfactual.combined_score), 4)
    findings: list[AuditFinding] = []
    if ungrounded:
        findings.append(AuditFinding(
            code="ungrounded_skills", severity="review_required",
            detail="Some extracted skills are not present verbatim in the resume.",
        ))
        findings.append(AuditFinding(
            code="semantic_index_unverified", severity="review_required",
            detail="Existing embeddings may contain unsupported skill claims; reprocess the resume.",
        ))
    if delta > SCORE_DELTA_REVIEW_THRESHOLD:
        findings.append(AuditFinding(
            code="score_sensitivity", severity="review_required",
            detail="The evidence-only counterfactual changes the combined score by more than 5 percentage points.",
        ))
    if not required_skills:
        findings.append(AuditFinding(
            code="missing_job_criteria", severity="review_required",
            detail="The published job has no explicit skills to support matching.",
        ))
    if any(item.relationship == "related" for item in baseline.matches):
        findings.append(AuditFinding(
            code="related_skill_assumptions", severity="info",
            detail="Related skills are not evidence of proficiency in the required skill.",
        ))
    review = any(item.severity == "review_required" for item in findings)
    return BiasAuditReport(
        job_id=baseline.job_id, resume_id=baseline.resume_id,
        baseline=baseline, evidence_only_score=counterfactual.combined_score,
        score_delta=delta, review_required=review, findings=findings,
        assessment="requires_human_review" if review else "limited_checks_passed",
    )
