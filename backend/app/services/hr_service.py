"""Invitation-only HR onboarding. Requires approved organizations."""
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException
from app.database.collections import CollectionName
from app.repositories.invitation_repository import InvitationRepository
from app.schemas.hr_schema import HRActivationResponse, HRInviteResponse
from app.security.password_manager import hash_password
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context
from app.services.email_service import send_hr_invitation

INVITATION_HOURS = 48


class HRService:
    def __init__(self, database: AsyncDatabase):
        self.db = database
        self.invites = InvitationRepository(database)

    async def invite(self, *, token: str, tenant_id: ObjectId, email: str) -> HRInviteResponse:
        context = await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.MEMBERS_MANAGE,
        )
        if context.role != OrganizationRole.ORGANIZATION_ADMIN:
            raise ForbiddenException("Organization Admin role required")
        org = await self.db[CollectionName.ORGANIZATIONS.value].find_one({
            "_id": tenant_id, "status": "approved",
        })
        if org is None:
            raise ForbiddenException("Organization approval is required")
        address = email.strip().lower()
        if await self.db[CollectionName.USERS.value].find_one({"email": address}):
            raise ConflictException("An account with this email already exists")
        pending = await self.db[CollectionName.INVITATIONS.value].find_one({
            "tenant_id": tenant_id, "email": address,
            "status": "pending", "expires_at": {"$gt": datetime.now(timezone.utc)},
        })
        if pending is not None:
            raise ConflictException("An active HR invitation already exists")
        secret = secrets.token_urlsafe(32)
        digest = hashlib.sha256(secret.encode()).hexdigest()
        expires = datetime.now(timezone.utc) + timedelta(hours=INVITATION_HOURS)
        invite_id = await self.invites.create(
            tenant_id=tenant_id, email=address, token_hash=digest,
            inviter_id=context.user_id, expires_at=expires,
        )
        try:
            await send_hr_invitation(
                address, secret, organization_name=org.get("name", "your organization"),
                expires_hours=INVITATION_HOURS,
            )
        except BaseException:
            await self.invites.revoke(invite_id)
            raise
        return HRInviteResponse()

    async def activate(self, *, token: str, full_name: str, password: str) -> HRActivationResponse:
        digest = hashlib.sha256(token.encode()).hexdigest()
        invitation = await self.invites.find_pending(digest)
        if invitation is None:
            raise BadRequestException("Invalid or expired invitation")
        tenant_id = invitation["tenant_id"]
        hashed = hash_password(password)
        now = datetime.now(timezone.utc)
        user_id = ObjectId()

        async def apply(session):
            org = await self.db[CollectionName.ORGANIZATIONS.value].find_one(
                {"_id": tenant_id, "status": "approved"}, session=session,
            )
            if org is None:
                raise ForbiddenException("Organization is not approved")
            if await self.db[CollectionName.USERS.value].find_one(
                {"email": invitation["email"]}, session=session,
            ):
                raise ConflictException("Account already registered")
            claimed = await self.invites.mark_accepted(digest, user_id, session=session)
            if not claimed:
                raise BadRequestException("Invitation already used or expired")
            await self.db[CollectionName.USERS.value].insert_one({
                "_id": user_id, "email": invitation["email"],
                "full_name": full_name.strip(), "password_hash": hashed,
                "account_type": "hr", "email_verified": True, "is_active": True,
                "created_at": now, "updated_at": now,
            }, session=session)
            await self.db[CollectionName.MEMBERSHIPS.value].insert_one({
                "tenant_id": tenant_id, "user_id": user_id,
                "role": OrganizationRole.RECRUITER.value, "status": "active",
                "created_at": now, "updated_at": now,
            }, session=session)

        try:
            async with self.db.client.start_session() as session:
                await session.with_transaction(apply)
        except DuplicateKeyError:
            raise ConflictException("Account already registered or invitation used") from None
        return HRActivationResponse(tenant_id=str(tenant_id))
