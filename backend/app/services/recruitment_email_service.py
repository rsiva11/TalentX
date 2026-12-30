"""Explicit human approval; no model or public caller chooses the recipient."""
from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from app.core.config import get_settings
from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException, ServiceUnavailableException
from app.mcp.email_templates import digest, seal, unseal
from app.repositories.recruitment_email_repository import RecruitmentEmailRepository, event_id, now
from app.schemas.recruitment_email_schema import EmailHistory, EmailPreview, EmailKind
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context
from app.services.recruitment_email_policy import snapshot


def history_view(doc):
    return EmailHistory.model_validate({**doc, "id": str(doc["_id"])})


def preview_view(doc, settings):
    payload = unseal(settings, doc["payload"])
    return EmailPreview(**history_view(doc).model_dump(),
                        recipient=payload["recipient"], subject=payload["subject"], body=payload["body"])


class RecruitmentEmailService:
    def __init__(self, db):
        self.db = db
        self.repo = RecruitmentEmailRepository(db)

    async def actor(self, token, tenant):
        actor = await resolve_tenant_context(self.db, token, tenant, permission=Permission.APPLICATIONS_REVIEW)
        if actor.role not in {OrganizationRole.RECRUITER, OrganizationRole.ORGANIZATION_ADMIN}:
            raise ForbiddenException()
        return actor

    @staticmethod
    def enabled():
        settings = get_settings()
        if not settings.recruitment_email_enabled:
            raise ServiceUnavailableException("Recruitment email is disabled")
        return settings

    async def get_doc(self, tenant, email_id):
        doc = await self.repo.get(tenant, email_id)
        if not doc:
            raise NotFoundException("Recruitment email not found")
        return doc

    async def create(self, token, tenant, body):
        actor = await self.actor(token, tenant)
        if actor.role != OrganizationRole.RECRUITER:
            raise ForbiddenException("HR recruiter must draft recruitment email")
        settings = self.enabled()
        app_id = ObjectId(body.application_id)
        resource = ObjectId(body.resource_id) if body.resource_id else None
        kind = body.kind.value
        payload = await snapshot(self.repo, settings, tenant, app_id, kind, resource, body.offer_text)
        identifier = event_id(tenant, app_id, kind, resource, payload["version"])
        stamp = now()
        doc = {"_id": identifier, "tenant_id": tenant, "application_id": app_id,
               "resource_id": resource, "kind": kind, "payload": seal(settings, payload),
               "content_hash": digest(payload), "status": "draft", "attempts": 0,
               "created_by": actor.user_id, "created_at": stamp, "updated_at": stamp}
        try:
            saved = await self.repo.insert(doc)
        except DuplicateKeyError:
            raise ConflictException("An immutable communication already exists for this event") from None
        return preview_view(saved, settings)

    async def get(self, token, tenant, email_id, *, preview=False):
        await self.actor(token, tenant)
        doc = await self.get_doc(tenant, email_id)
        return preview_view(doc, get_settings()) if preview else history_view(doc)

    async def history(self, token, tenant, limit, offset):
        await self.actor(token, tenant)
        return [history_view(doc) for doc in await self.repo.history(tenant, limit, offset)]

    async def approve(self, token, tenant, email_id, body):
        actor = await self.actor(token, tenant)
        settings = self.enabled()
        doc = await self.get_doc(tenant, email_id)
        if doc["content_hash"] != body.content_hash:
            raise ConflictException("Preview changed; review the exact communication again")
        status = doc["status"]
        if status == "draft":
            if actor.role != OrganizationRole.RECRUITER:
                raise ForbiddenException("HR approval required")
            target = "pending_admin" if doc["kind"] == EmailKind.OFFER else "queued"
            fields = {"hr_approved_by": actor.user_id, "hr_approved_at": now()}
        elif status == "pending_admin":
            if actor.role != OrganizationRole.ORGANIZATION_ADMIN or actor.user_id == doc.get("hr_approved_by"):
                raise ForbiddenException("Independent company administrator approval required")
            if not await self.repo.member(tenant, doc["hr_approved_by"], "recruiter"):
                raise ConflictException("HR approval is no longer valid")
            target = "queued"
            fields = {"admin_approved_by": actor.user_id, "admin_approved_at": now()}
        else:
            raise ConflictException("Email is not awaiting approval")
        original = unseal(settings, doc["payload"])
        current = await snapshot(self.repo, settings, tenant, doc["application_id"], doc["kind"],
                                 doc["resource_id"], original.get("offer_text"))
        if digest(original) != body.content_hash or digest(current) != body.content_hash:
            raise ConflictException("Source record or recipient changed; do not send this draft")
        if target == "queued":
            fields["next_attempt_at"] = now()
        result = await self.repo.transition(tenant, email_id, status, target, **fields)
        if not result:
            raise ConflictException("Email state changed concurrently")
        return history_view(result)

    async def cancel(self, token, tenant, email_id):
        actor = await self.actor(token, tenant)
        doc = await self.get_doc(tenant, email_id)
        if doc["status"] not in {"draft", "pending_admin", "queued"}:
            raise ConflictException("Only unsubmitted emails may be cancelled")
        if doc["attempts"] != 0:
            raise ConflictException("Prior delivery attempt requires operational review")
        result = await self.repo.transition(tenant, email_id, doc["status"], "cancelled",
                                            cancelled_by=actor.user_id, cancelled_at=now())
        if not result:
            raise ConflictException("Email state changed concurrently")
        return history_view(result)
