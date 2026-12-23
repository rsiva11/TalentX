"""Self-service organization application, approval and bootstrap admin activation.""" 
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import (
    BadRequestException, ConflictException, ForbiddenException, NotFoundException,
)
from app.database.collections import CollectionName
from app.repositories.audit_repository import AuditRepository, AuditEvent
from app.schemas.organization_schema import (
    OrganizationAdminActivationResponse, OrganizationApplicationResponse,
    OrganizationApplyRequest, OrganizationReviewResponse, PendingOrganizationResponse,
)
from app.security.authorization import require_platform_permission_for_user
from app.security.rbac import Permission
from app.security.password_manager import hash_password
from app.services.email_service import send_company_admin_invitation, send_organization_rejection

ADMIN_INVITATION_HOURS = 48


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


class OrganizationService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.organizations = db[CollectionName.ORGANIZATIONS.value]
        self.users = db[CollectionName.USERS.value]
        self.invitations = db[CollectionName.INVITATIONS.value]
        self.audit = AuditRepository(db)

    async def apply(self, request: OrganizationApplyRequest) -> OrganizationApplicationResponse:
        email = str(request.admin_email).strip().lower()
        if await self.users.find_one({"email": email}, {"_id": 1}):
            raise ConflictException("This email already has an account")
        now = datetime.now(timezone.utc)
        doc = {
            "name": request.name.strip(), "admin_name": request.admin_name.strip(),
            "admin_email": email, "website": str(request.website) if request.website else None,
            "description": request.description.strip(), "status": "pending",
            "created_at": now, "updated_at": now,
        }
        try:
            result = await self.organizations.insert_one(doc)
        except DuplicateKeyError:
            raise ConflictException("Organization application already exists for this email") from None
        return OrganizationApplicationResponse(organization_id=str(result.inserted_id))

    async def pending(self, access_token: str) -> list[PendingOrganizationResponse]:
        await require_platform_permission_for_user(self.db, access_token, Permission.ORGANIZATIONS_REVIEW)
        docs = await self.organizations.find({"status": "pending"}).sort("created_at", 1).to_list(length=100)
        return [
            PendingOrganizationResponse(
                organization_id=str(doc["_id"]), name=doc["name"],
                admin_name=doc["admin_name"], admin_email=doc["admin_email"],
            ) for doc in docs
        ]

    async def approve(self, access_token: str, organization_id: ObjectId) -> OrganizationReviewResponse:
        admin_id = await require_platform_permission_for_user(self.db, access_token, Permission.ORGANIZATIONS_REVIEW)
        now = datetime.now(timezone.utc)
        # Support retrying notification if SMTP failed; approval must never be public.
        doc = await self.organizations.find_one({"_id": organization_id})
        if not doc:
            raise NotFoundException("Organization not found")
        if doc["status"] == "rejected":
            raise ConflictException("Rejected organization cannot be approved")
        if doc["status"] == "pending":
            claimed = await self.organizations.update_one(
                {"_id": organization_id, "status": "pending"},
                {"$set": {"status": "approved", "reviewed_by": admin_id,
                          "reviewed_at": now, "updated_at": now}},
            )
            if claimed.modified_count != 1:
                raise ConflictException("Organization review was updated; retry")
            await self.audit.record(AuditEvent.ORGANIZATION_APPROVED, actor_id=admin_id, target_id=organization_id)
        elif doc["status"] != "approved":
            raise ConflictException("Organization status is invalid")

        if await self.db[CollectionName.MEMBERSHIPS.value].find_one({
            "tenant_id": organization_id, "role": "organization_admin", "status": "active",
        }):
            return OrganizationReviewResponse(
                organization_id=str(organization_id), status="approved", notification_sent=False,
            )

        token = secrets.token_urlsafe(32)
        expires = datetime.now(timezone.utc) + timedelta(hours=ADMIN_INVITATION_HOURS)
        # Replace previous unredeemed invitations on resend; only a new token is valid.
        await self.invitations.update_many(
            {"tenant_id": organization_id, "role": "organization_admin", "status": "pending"},
            {"$set": {"status": "revoked", "updated_at": datetime.now(timezone.utc)}},
        )
        invitation = await self.invitations.insert_one({
            "tenant_id": organization_id, "email": doc["admin_email"],
            "role": "organization_admin", "token_hash": _hash(token),
            "invited_by": admin_id, "status": "pending", "expires_at": expires,
            "created_at": now, "updated_at": now,
        })
        try:
            await send_company_admin_invitation(
                doc["admin_email"], token, organization_name=doc["name"],
                expires_hours=ADMIN_INVITATION_HOURS,
            )
        except BaseException:
            await self.invitations.update_one(
                {"_id": invitation.inserted_id, "status": "pending"},
                {"$set": {"status": "revoked", "updated_at": datetime.now(timezone.utc)}},
            )
            raise
        await self.audit.record(AuditEvent.ADMIN_INVITATION_SENT, actor_id=admin_id, target_id=organization_id)
        return OrganizationReviewResponse(
            organization_id=str(organization_id), status="approved", notification_sent=True,
        )

    async def resend_admin_invitation(
        self, access_token: str, organization_id: ObjectId,
    ) -> OrganizationReviewResponse:
        await require_platform_permission_for_user(
            self.db, access_token, Permission.ORGANIZATIONS_REVIEW,
        )
        organization = await self.organizations.find_one({
            "_id": organization_id, "status": "approved",
        }, projection={"_id": 1})
        if organization is None:
            raise ConflictException("Only approved organizations can receive setup invitations")
        result = await self.approve(access_token, organization_id)
        if not result.notification_sent:
            raise ConflictException("Organization Admin is already active")
        return result

    async def reject(self, access_token: str, organization_id: ObjectId, reason: str) -> OrganizationReviewResponse:
        admin_id = await require_platform_permission_for_user(self.db, access_token, Permission.ORGANIZATIONS_REVIEW)
        now = datetime.now(timezone.utc)
        doc = await self.organizations.find_one_and_update(
            {"_id": organization_id, "status": "pending"},
            {"$set": {
                "status": "rejected", "reviewed_by": admin_id, "reviewed_at": now,
                "rejection_reason": reason.strip(), "updated_at": now,
            }},
        )
        if not doc:
            raise ConflictException("Pending organization application not found")
        await self.audit.record(AuditEvent.ORGANIZATION_REJECTED, actor_id=admin_id, target_id=organization_id)
        # Persist rejection even if notification cannot be delivered.
        await send_organization_rejection(
            doc["admin_email"], organization_name=doc["name"], reason=reason.strip(),
        )
        return OrganizationReviewResponse(
            organization_id=str(organization_id), status="rejected", notification_sent=True,
        )

    async def activate_admin(self, token: str, password: str) -> OrganizationAdminActivationResponse:
        digest = _hash(token)
        invitation = await self.invitations.find_one({
            "token_hash": digest, "role": "organization_admin",
            "status": "pending", "expires_at": {"$gt": datetime.now(timezone.utc)},
        })
        if not invitation:
            raise BadRequestException("Invalid or expired admin setup token")
        tenant_id = invitation["tenant_id"]
        hashed = hash_password(password)
        now = datetime.now(timezone.utc)
        user_id = ObjectId()

        async def commit(session):
            org = await self.organizations.find_one(
                {"_id": tenant_id, "status": "approved"}, session=session,
            )
            if not org or org["admin_email"] != invitation["email"]:
                raise ForbiddenException("Organization setup is not authorized")
            if await self.users.find_one({"email": invitation["email"]}, session=session):
                raise ConflictException("Account already exists for organization admin")
            result = await self.invitations.update_one(
                {"_id": invitation["_id"], "status": "pending",
                 "expires_at": {"$gt": datetime.now(timezone.utc)}},
                {"$set": {"status": "accepted", "accepted_by": user_id, "updated_at": now}},
                session=session,
            )
            if result.modified_count != 1:
                raise BadRequestException("Admin setup token already used")
            await self.users.insert_one({
                "_id": user_id, "email": invitation["email"],
                "full_name": org["admin_name"], "password_hash": hashed,
                "account_type": "organization_admin", "email_verified": True,
                "is_active": True, "created_at": now, "updated_at": now,
            }, session=session)
            await self.db[CollectionName.MEMBERSHIPS.value].insert_one({
                "tenant_id": tenant_id, "user_id": user_id,
                "role": "organization_admin", "status": "active",
                "created_at": now, "updated_at": now,
            }, session=session)

        try:
            async with self.db.client.start_session() as session:
                await session.with_transaction(commit)
        except DuplicateKeyError:
            raise ConflictException("Admin already activated") from None
        await self.audit.record(AuditEvent.ORGANIZATION_ADMIN_ACTIVATED, actor_id=user_id, target_id=tenant_id)
        return OrganizationAdminActivationResponse(organization_id=str(tenant_id))
