"""Fixed internal email capability names, never selected by model output."""
from app.observability.guardrail_metrics import SecurityEvent, record_security_event
SUBMISSION_TOOLS = frozenset({
    "submit_approved_recruitment_email", "submit_assessment_invitation",
    "submit_application_status", "submit_approved_offer_letter", "submit_interview_reminder",
})
EMAIL_TOOLS = SUBMISSION_TOOLS | frozenset({
    "send_candidate_verification_code", "send_hr_invitation",
    "send_company_admin_invitation", "send_organization_rejection",
    "send_supporter_invitation", "send_password_reset", "send_interview_invitation",
})
EMAIL_QUERY_TOOLS = frozenset({"recruitment_email_status", "recruitment_email_history"})


def require_tool(name):
    if not isinstance(name, str) or name not in EMAIL_TOOLS | EMAIL_QUERY_TOOLS:
        record_security_event(SecurityEvent.TOOL_NOT_ALLOWED)
        raise ValueError("MCP_TOOL_NOT_ALLOWED")
