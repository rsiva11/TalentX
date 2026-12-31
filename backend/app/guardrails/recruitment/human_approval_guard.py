"""Human decision invariants; never accept model-generated approvals."""
from bson import ObjectId

from app.core.exceptions import ConflictException, ForbiddenException
from app.guardrails.output.bias_guard import require_job_related_reason


def require_independent_reviewer(record, reviewer_id):
    if (not isinstance(reviewer_id, ObjectId)
            or not isinstance(record.get("recommended_by"), ObjectId)
            or reviewer_id == record["recommended_by"]):
        raise ForbiddenException("Independent company administrator required")
    if record.get("status") != "pending_approval":
        raise ConflictException("Hiring recommendation is not pending")


def require_bound_interview(application, interview):
    if (not interview or interview.get("status") != "completed"
            or any(interview.get(key) != application.get(key)
                   for key in ("tenant_id", "job_id", "candidate_id"))
            or interview.get("application_id") != application.get("_id")
            or interview.get("feedback", {}).get("recommendation") != "proceed"):
        raise ConflictException("Verified completed interview required")


def require_reason(reason):
    if not isinstance(reason, str) or not 10 <= len(reason.strip()) <= 3000:
        raise ConflictException("Human decision reason required")
    require_job_related_reason(reason)


def require_final_approval(record):
    if (not record or record.get("status") != "approved"
            or not isinstance(record.get("recommended_by"), ObjectId)
            or not isinstance(record.get("decided_by"), ObjectId)
            or record["recommended_by"] == record["decided_by"]
            or not record.get("decided_at")):
        raise ConflictException("Independent human hiring approval required")
    require_reason(record.get("decision_reason"))
    require_reason(record.get("justification"))
