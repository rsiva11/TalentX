"""Reconstruct permitted mail from authoritative tenant-scoped domain records."""
from datetime import timezone

from app.core.exceptions import ConflictException, NotFoundException
from app.database.collections import CollectionName
from app.guardrails.recruitment.human_approval_guard import require_final_approval
from app.mcp.email_templates import render
from app.mcp.smtp_transport import address
from app.repositories.recruitment_email_repository import now
from app.schemas.recruitment_email_schema import EmailKind


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


async def snapshot(repo, settings, tenant, application_id, kind, resource_id, offer_text=None):
    app = await repo.resource(CollectionName.APPLICATIONS.value, tenant, application_id)
    org = await repo.organization(tenant)
    if not app or not org:
        raise NotFoundException("Application or organization not found")
    user = await repo.user(app["candidate_id"])
    if not user or user.get("account_type") != "candidate" or user.get("is_active") is not True or user.get("email_verified") is not True:
        raise ConflictException("Candidate is not active and verified")
    context = {"organization": org["name"], "job": app["job_title"],
               "portal": settings.email_public_base_url.rstrip("/")}
    version = "v1"
    if kind == EmailKind.ASSESSMENT:
        rec = await repo.resource(CollectionName.ASSESSMENTS.value, tenant, resource_id)
        if not rec or rec["job_id"] != app["job_id"] or rec["status"] != "published" or app["status"] in {"rejected", "withdrawn"}:
            raise ConflictException("Published assessment is not available for this application")
        context["assessment"] = rec["title"]
    elif kind == EmailKind.APPLICATION:
        context["status"] = app["status"]
        version = "v1:" + str(app["status"]) + ":" + utc(app["updated_at"]).isoformat()
    elif kind == EmailKind.OFFER:
        rec = await repo.resource(CollectionName.HIRING.value, tenant, resource_id)
        if not rec or rec["application_id"] != application_id or rec["candidate_id"] != app["candidate_id"] or rec["status"] != "approved" or not rec.get("decided_by") or not offer_text:
            raise ConflictException("Company-approved hiring decision and human offer text required")
        require_final_approval(rec)
        if rec.get("job_id") != app.get("job_id"):
            raise ConflictException("Hiring decision does not match job")
        if app["status"] != "shortlisted":
            raise ConflictException("Application no longer eligible for offer")
        context["offer_text"] = offer_text
    elif kind == EmailKind.INTERVIEW:
        rec = await repo.resource(CollectionName.INTERVIEWS.value, tenant, resource_id)
        if (not rec or rec["application_id"] != application_id or rec["candidate_id"] != app["candidate_id"]
                or rec["status"] != "invited" or not rec.get("expires_at")
                or utc(rec["expires_at"]) <= now() or not rec.get("sent_at")):
            raise ConflictException("No upcoming, active interview invitation")
        context["available"] = utc(rec["sent_at"]).isoformat()
        context["expires"] = utc(rec["expires_at"]).isoformat()
    else:
        raise ConflictException("Unsupported recruitment email")
    subject, body = render(kind, **context)
    return {"recipient": address(user["email"]), "subject": subject, "body": body,
            "offer_text": offer_text, "candidate_id": str(app["candidate_id"]),
            "version": version}
