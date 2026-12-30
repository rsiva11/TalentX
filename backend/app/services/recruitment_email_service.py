"""Authorize explicit HR actions against persisted recruitment evidence."""
from hashlib import sha256
from uuid import UUID

from bson import ObjectId

from app.core.config import get_settings
from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException, ServiceUnavailableException
from app.repositories.email_repository import EmailRepository, now
from app.repositories.membership_repository import MembershipRepository
from app.schemas.email_schema import EmailKind
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context


def delivery_key(tenant, kind, application, resource, revision):
    return sha256("|".join(map(str, (tenant, kind, application, resource, revision))).encode()).hexdigest()


def public_record(doc):
    return {key: str(value) if isinstance(value, ObjectId) else value
            for key, value in doc.items()
            if key in {"_id", "kind", "application_id", "resource_id", "approved_by",
                       "status", "attempts", "created_at", "updated_at", "accepted_at", "last_code"}}


async def evidence(db, tenant, application_id, kind, resource_id):
    app = await db["applications"].find_one({"_id": application_id, "tenant_id": tenant})
    if not app:
        raise NotFoundException("Application not found")
    if kind == EmailKind.APPLICATION:
        if resource_id is not None or app["status"] not in {"submitted", "under_review", "shortlisted", "rejected"}:
            raise ConflictException("Invalid application status communication")
        revision = app["status"]
    elif kind == EmailKind.ASSESSMENT:
        if resource_id is None or app["status"] == "rejected":
            raise ConflictException("Eligible application and published assessment required")
        assessment = await db["assessments"].find_one({
            "_id": resource_id, "tenant_id": tenant, "job_id": app["job_id"], "status": "published",
        })
        if not assessment:
            raise NotFoundException("Published assessment not found")
        revision = "published"
    elif kind == EmailKind.OFFER:
        if resource_id is None or app["status"] != "shortlisted":
            raise ConflictException("Eligible application and approved hiring required")
        hiring = await db["hiring"].find_one({
            "_id": resource_id, "tenant_id": tenant, "application_id": application_id,
            "candidate_id": app["candidate_id"], "status": "approved",
        })
        offer = await db["approved_offer_letters"].find_one({"_id": resource_id, "tenant_id": tenant})
        if not hiring or not offer or hiring["decided_by"] != offer["approved_by"]:
            raise ConflictException("Company-admin approved letter required")
        revision = offer["digest"]
    else:
        raise BadRequestException("Unsupported email kind")
    candidate = await db["users"].find_one({
        "_id": app["candidate_id"], "account_type": "candidate", "is_active": True, "email_verified": True,
    })
    org = await db["organizations"].find_one({"_id": tenant, "status": "approved"})
    if not candidate or not org or not candidate.get("email"):
        raise ConflictException("Verified candidate and approved organization required")
    return app, candidate, org, revision


class RecruitmentEmailService:
    def __init__(self, db):
        self.db = db
        self.repo = EmailRepository(db)

    async def approve_offer(self, token, tenant, hiring_id, body):
        actor = await resolve_tenant_context(self.db, token, tenant, permission=Permission.APPLICATIONS_REVIEW)
        if actor.role != OrganizationRole.ORGANIZATION_ADMIN or body.approved is not True:
            raise ForbiddenException("Explicit company administrator approval required")
        hiring = await self.db["hiring"].find_one({
            "_id": hiring_id, "tenant_id": tenant, "status": "approved", "decided_by": actor.user_id,
        })
        if not hiring:
            raise ConflictException("Hiring decision approved by this administrator required")
        letter = body.letter.strip()
        if len(letter) < 20:
            raise BadRequestException("Offer letter is too short")
        digest = sha256(letter.encode()).hexdigest()
        record = await self.repo.approve_offer({
            "_id": hiring_id, "tenant_id": tenant, "approved_by": actor.user_id,
            "letter": letter, "digest": digest, "created_at": now(),
        })
        if record is None or record["digest"] != digest:
            raise ConflictException("An immutable approved letter already exists")
        return {"hiring_id": str(hiring_id), "digest": digest, "approved": True}

    async def approve(self, token, tenant, body):
        actor = await resolve_tenant_context(self.db, token, tenant, permission=Permission.APPLICATIONS_REVIEW)
        if actor.role != OrganizationRole.RECRUITER or body.approved is not True:
            raise ForbiddenException("Explicit HR recruiter approval required")
        settings = get_settings()
        if not settings.mcp_enabled or not settings.mcp_email_enabled:
            raise ServiceUnavailableException("Email is disabled")
        application_id = ObjectId(body.application_id)
        resource = ObjectId(body.resource_id) if body.resource_id else None
        app, _, _, revision = await evidence(self.db, tenant, application_id, body.kind, resource)
        if body.workflow_id:
            try:
                thread = str(UUID(body.workflow_id))
            except ValueError:
                raise BadRequestException("Invalid workflow identifier") from None
            workflow = await self.db["workflow_executions"].find_one({
                "_id": thread, "tenant_id": str(tenant), "application_id": str(application_id),
                "status": "acknowledged",
            })
            if not workflow:
                raise ConflictException("Acknowledged workflow for this application required")
        key = delivery_key(tenant, body.kind.value, application_id, resource, revision)
        current = now()
        record = await self.repo.enqueue({
            "_id": key, "tenant_id": tenant, "kind": body.kind.value,
            "application_id": application_id, "resource_id": resource,
            "candidate_id": app["candidate_id"], "revision": revision,
            "approved_by": actor.user_id, "workflow_id": body.workflow_id,
            "status": "queued", "attempts": 0, "created_at": current,
            "updated_at": current, "next_attempt_at": current,
        })
        if not record:
            raise ConflictException("Delivery key conflict")
        return public_record(record)

    async def history(self, token, tenant, limit, offset):
        await resolve_tenant_context(self.db, token, tenant, permission=Permission.APPLICATIONS_REVIEW)
        return [public_record(doc) for doc in await self.repo.history(tenant, limit, offset)]


async def approval_still_active(db, doc):
    member = await MembershipRepository(db).active_membership(doc["approved_by"], doc["tenant_id"])
    user = await db["users"].find_one({"_id": doc["approved_by"], "is_active": True, "account_type": "hr"})
    return bool(user and user.get("platform_role") is None and member and member.get("role") == "recruiter")
