"""Trusted MCP entry point: one lease, persisted approvals, no arbitrary recipient."""
from bson import ObjectId
from pymongo import AsyncMongoClient

from app.core.config import get_settings
from app.core.exceptions import TalentXException
from app.mcp.email_templates import digest, unseal
from app.mcp.smtp_transport import send_message
from app.repositories.recruitment_email_repository import RecruitmentEmailRepository
from app.services.recruitment_email_policy import snapshot


async def submit_approved(tenant_id: str, email_id: str, lease: str, *, expected_kind: str | None = None) -> str:
    settings = get_settings()
    if not (settings.recruitment_email_enabled and settings.mcp_email_enabled and settings.mcp_enabled):
        return "failed"
    if not ObjectId.is_valid(tenant_id) or not ObjectId.is_valid(email_id) or len(lease) != 32:
        return "failed"
    tenant, identifier = ObjectId(tenant_id), ObjectId(email_id)
    async with AsyncMongoClient(settings.mongodb_uri.get_secret_value(),
                                serverSelectionTimeoutMS=settings.mongodb_timeout_ms) as client:
        repo = RecruitmentEmailRepository(client[settings.mongodb_database])
        doc = await repo.begin_submission(tenant, identifier, lease, expected_kind=expected_kind)
        if not doc:
            # A repeated call must never submit twice or overwrite acceptance.
            return "unknown"
        try:
            if not await repo.organization(tenant):
                return "failed"
            if doc.get("kind") not in {"assessment_invitation", "application_status",
                                       "offer_letter", "interview_reminder"}:
                return "failed"
            hr = doc.get("hr_approved_by")
            admin = doc.get("admin_approved_by")
            if not hr or not await repo.member(tenant, hr, "recruiter"):
                return "failed"
            if doc["kind"] == "offer_letter" and (
                not admin or admin == hr or not await repo.member(tenant, admin, "organization_admin")
            ):
                return "failed"
            payload = unseal(settings, doc["payload"])
            current = await snapshot(repo, settings, tenant, doc["application_id"],
                                     doc["kind"], doc["resource_id"], payload.get("offer_text"))
            if digest(payload) != doc["content_hash"] or digest(current) != doc["content_hash"]:
                return "failed"
            message_id = f"<talentx.{identifier}@{settings.smtp_from_email.rsplit('@', 1)[-1]}>"
            return await send_message(settings, payload["recipient"], payload["subject"],
                                      payload["body"], message_id)
        except (TalentXException, ValueError):
            return "failed"
