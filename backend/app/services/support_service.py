"""Platform supporters respond to candidate-only queries; never manage organizations.""" 
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.database.collections import CollectionName
from app.repositories.audit_repository import AuditRepository, AuditEvent
from app.schemas.support_schema import SupportTicketResponse, SupportQueueItem
from app.security.authorization import require_platform_permission_for_user
from app.security.jwt_manager import decode_access_token
from app.security.password_manager import hash_password
from app.security.rbac import Permission, PlatformRole
from app.services.email_service import send_supporter_invitation
from app.services.notification_service import NotificationService


class SupportService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.users = db[CollectionName.USERS.value]
        self.invites = db[CollectionName.INVITATIONS.value]
        self.tickets = db[CollectionName.SUPPORT_QUERIES.value]
        self.audit = AuditRepository(db)

    async def invite(self, access_token: str, email: str, name: str) -> None:
        admin = await require_platform_permission_for_user(self.db, access_token, Permission.SUPPORTERS_INVITE)
        normalized = email.strip().lower()
        if await self.users.find_one({"email": normalized}):
            raise ConflictException("Account already exists")
        if await self.invites.find_one({
            "email": normalized, "role": PlatformRole.SUPPORTER.value,
            "status": "pending", "expires_at": {"$gt": datetime.now(timezone.utc)},
        }):
            raise ConflictException("Active supporter invitation already exists")
        raw = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        digest = hashlib.sha256(raw.encode()).hexdigest()
        doc = await self.invites.insert_one({
            "email": normalized, "full_name": name.strip(),
            "role": PlatformRole.SUPPORTER.value, "token_hash": digest,
            "invited_by": admin, "status": "pending",
            "expires_at": now + timedelta(hours=48),
            "created_at": now, "updated_at": now,
        })
        try:
            await send_supporter_invitation(normalized, raw, expires_hours=48)
        except BaseException:
            await self.invites.update_one(
                {"_id": doc.inserted_id, "status": "pending"},
                {"$set": {"status": "revoked", "updated_at": datetime.now(timezone.utc)}},
            )
            raise
        await self.audit.record(AuditEvent.SUPPORTER_INVITED, actor_id=admin, target_id=doc.inserted_id)

    async def activate(self, token: str, password: str) -> None:
        digest = hashlib.sha256(token.encode()).hexdigest()
        invite = await self.invites.find_one({
            "token_hash": digest, "role": PlatformRole.SUPPORTER.value,
            "status": "pending", "expires_at": {"$gt": datetime.now(timezone.utc)},
        })
        if not invite:
            raise BadRequestException("Invalid or expired supporter invitation")
        hashed = hash_password(password)
        now = datetime.now(timezone.utc)
        async def commit(session):
            if await self.users.find_one({"email": invite["email"]}, session=session):
                raise ConflictException("Account already registered")
            update = await self.invites.update_one(
                {"_id": invite["_id"], "role": PlatformRole.SUPPORTER.value,
                 "status": "pending", "expires_at": {"$gt": datetime.now(timezone.utc)}},
                {"$set": {"status": "accepted", "updated_at": now}}, session=session,
            )
            if update.modified_count != 1:
                raise BadRequestException("Invitation already used or expired")
            await self.users.insert_one({
                "email": invite["email"], "full_name": invite["full_name"],
                "password_hash": hashed, "platform_role": PlatformRole.SUPPORTER.value,
                "account_type": "supporter", "email_verified": True, "is_active": True,
                "created_at": now, "updated_at": now,
            }, session=session)
        try:
            async with self.db.client.start_session() as session:
                await session.with_transaction(commit)
        except DuplicateKeyError:
            raise ConflictException("Account already registered") from None
        await self.audit.record(AuditEvent.SUPPORTER_ACTIVATED)

    async def _candidate(self, token: str) -> ObjectId:
        candidate_id = decode_access_token(token)
        user = await self.users.find_one({
            "_id": candidate_id, "is_active": True,
            "account_type": "candidate", "email_verified": True,
        })
        if user is None:
            raise ForbiddenException("Verified candidate account required")
        return candidate_id

    async def _company_actor(self, token: str, tenant_id: ObjectId, *, admin: bool = False) -> ObjectId:
        from app.security.tenant_context import resolve_tenant_context
        from app.security.rbac import OrganizationRole, Permission
        context = await resolve_tenant_context(
            self.db, token, tenant_id,
            permission=Permission.ORGANIZATION_MANAGE if admin else Permission.APPLICATIONS_REVIEW,
        )
        needed = OrganizationRole.ORGANIZATION_ADMIN if admin else OrganizationRole.RECRUITER
        if context.role != needed:
            raise ForbiddenException("Incorrect company support role")
        return context.user_id

    async def _platform_actor(self, token: str, *, admin: bool = False) -> ObjectId:
        return await require_platform_permission_for_user(
            self.db, token,
            Permission.PLATFORM_MANAGE if admin else Permission.SUPPORT_TICKETS_REPLY,
        )

    async def _notify_hr(self, tenant_id: ObjectId, ticket_id: ObjectId, *, escalated: bool = False) -> None:
        from app.repositories.notification_repository import NotificationRepository
        from app.security.rbac import OrganizationRole
        notifier = NotificationService(self.db)
        if escalated:
            await notifier.notify_admins(
                tenant_id, "support_escalated", "HR support escalation",
                "A candidate support issue needs company admin review.",
                "support_ticket", ticket_id, "support_escalated:" + str(ticket_id),
            )
            return
        recipients = await NotificationRepository(self.db).organization_recruiters(tenant_id)
        for recipient in recipients:
            await notifier.publish(
                recipient, "support_new", "New candidate HR support ticket",
                "A candidate has requested support concerning your organization's recruitment.",
                "support_ticket", ticket_id,
                event_key="company_support_new:" + str(ticket_id),
                tenant_id=tenant_id,
            )

    async def open_ticket(self, access_token: str, subject: str, message: str,
                          destination: str = "talentx_support",
                          organization_id: str | None = None) -> SupportTicketResponse:
        candidate_id = await self._candidate(access_token)
        tenant_id = None
        if destination == "company_hr":
            if organization_id is None or not ObjectId.is_valid(organization_id):
                raise BadRequestException("Choose a company you have applied to")
            tenant_id = ObjectId(organization_id)
            application = await self.db[CollectionName.APPLICATIONS.value].find_one({
                "tenant_id": tenant_id, "candidate_id": candidate_id,
            }, {"_id": 1})
            approved = await self.db[CollectionName.ORGANIZATIONS.value].find_one({
                "_id": tenant_id, "status": "approved",
            }, {"_id": 1})
            if application is None or approved is None:
                raise ForbiddenException("Company support is available only for your applications")
        elif destination != "talentx_support" or organization_id is not None:
            raise BadRequestException("Invalid support destination")
        now = datetime.now(timezone.utc)
        result = await self.tickets.insert_one({
            "candidate_id": candidate_id, "destination": destination,
            "tenant_id": tenant_id, "subject": subject.strip(),
            "message": message.strip(), "reply": None, "resolution": None,
            "escalation_reason": None, "status": "open",
            "created_at": now, "updated_at": now,
        })
        await self.audit.record(AuditEvent.SUPPORT_TICKET_CREATED,
                                actor_id=candidate_id, target_id=result.inserted_id,
                                tenant_id=tenant_id)
        if tenant_id is not None:
            await self._notify_hr(tenant_id, result.inserted_id)
        else:
            await NotificationService(self.db).notify_supporters(
                "New candidate support ticket", "A candidate opened a TalentX support request.",
                result.inserted_id,
            )
        doc = await self.tickets.find_one({"_id": result.inserted_id})
        return self._as_ticket(doc)

    @staticmethod
    def _as_ticket(document: dict) -> SupportTicketResponse:
        return SupportTicketResponse(
            ticket_id=str(document["_id"]), status=document["status"],
            subject=document["subject"], message=document["message"],
            reply=document.get("reply"), resolution=document.get("resolution"),
            escalation_reason=document.get("escalation_reason"),
            destination=document.get("destination", "talentx_support"),
            organization_id=(str(document["tenant_id"]) if document.get("tenant_id") else None),
        )

    async def my_tickets(self, access_token: str) -> list[SupportTicketResponse]:
        candidate_id = await self._candidate(access_token)
        docs = await self.tickets.find({"candidate_id": candidate_id}).sort(
            "created_at", -1,
        ).limit(100).to_list(length=100)
        return [self._as_ticket(doc) for doc in docs]

    async def queue(self, access_token: str, *, tenant_id: ObjectId | None = None,
                    escalated: bool = False) -> list[SupportQueueItem]:
        if tenant_id is None:
            await self._platform_actor(access_token, admin=escalated)
            selector = {
                "destination": {"$in": ["talentx_support", None]} if not escalated else "talentx_support",
                "status": "escalated" if escalated else {"$in": ["open", "answered"]},
            }
        else:
            await self._company_actor(access_token, tenant_id, admin=escalated)
            selector = {
                "destination": "company_hr", "tenant_id": tenant_id,
                "status": "escalated" if escalated else {"$in": ["open", "answered"]},
            }
        docs = await self.tickets.find(selector).sort(
            "created_at", -1,
        ).limit(100).to_list(length=100)
        return [SupportQueueItem(**self._as_ticket(doc).model_dump(),
                                 candidate_id=str(doc["candidate_id"])) for doc in docs]

    async def reply(self, access_token: str, ticket_id: str, message: str,
                    *, tenant_id: ObjectId | None = None) -> SupportTicketResponse:
        if not ObjectId.is_valid(ticket_id):
            raise BadRequestException("Invalid ticket identifier")
        if tenant_id is None:
            actor = await self._platform_actor(access_token)
            selector = {
                "_id": ObjectId(ticket_id), "status": "open",
                "$or": [{"destination": "talentx_support"}, {"destination": {"$exists": False}}],
            }
        else:
            actor = await self._company_actor(access_token, tenant_id)
            selector = {
                "_id": ObjectId(ticket_id), "status": "open",
                "destination": "company_hr", "tenant_id": tenant_id,
            }
        from pymongo import ReturnDocument
        now = datetime.now(timezone.utc)
        doc = await self.tickets.find_one_and_update(
            selector, {"$set": {
                "status": "answered", "reply": message.strip(), "answered_by": actor,
                "updated_at": now,
            }},
            return_document=ReturnDocument.AFTER,
        )
        if doc is None:
            raise NotFoundException("Open support ticket not found")
        await self.audit.record(AuditEvent.SUPPORT_TICKET_ANSWERED,
                                actor_id=actor, target_id=ObjectId(ticket_id), tenant_id=tenant_id)
        await NotificationService(self.db).publish(
            doc["candidate_id"], "support_reply", "Support ticket answered",
            "Your support ticket has received a reply.",
            "support_ticket", ObjectId(ticket_id),
            event_key="support_reply:" + ticket_id,
            tenant_id=tenant_id,
        )
        return self._as_ticket(doc)

    async def escalate(self, access_token: str, ticket_id: str, reason: str,
                       *, tenant_id: ObjectId | None = None) -> SupportTicketResponse:
        if not ObjectId.is_valid(ticket_id):
            raise BadRequestException("Invalid ticket identifier")
        if tenant_id is None:
            actor = await self._platform_actor(access_token)
            selector = {
                "_id": ObjectId(ticket_id), "status": {"$in": ["open", "answered"]},
                "$or": [{"destination": "talentx_support"}, {"destination": {"$exists": False}}],
            }
        else:
            actor = await self._company_actor(access_token, tenant_id)
            selector = {
                "_id": ObjectId(ticket_id), "tenant_id": tenant_id,
                "destination": "company_hr", "status": {"$in": ["open", "answered"]},
            }
        from pymongo import ReturnDocument
        now = datetime.now(timezone.utc)
        doc = await self.tickets.find_one_and_update(
            selector, {"$set": {
                "status": "escalated", "escalation_reason": reason.strip(),
                "escalated_by": actor, "escalated_at": now,
                "updated_at": now,
            }},
            return_document=ReturnDocument.AFTER,
        )
        if doc is None:
            raise NotFoundException("Ticket is unavailable for escalation")
        await self.audit.record(AuditEvent.SUPPORT_TICKET_ESCALATED,
                                actor_id=actor, target_id=ObjectId(ticket_id), tenant_id=tenant_id)
        if tenant_id is not None:
            await self._notify_hr(tenant_id, ObjectId(ticket_id), escalated=True)
        else:
            recipients = await self.users.find({
                "platform_role": "platform_admin", "is_active": True,
            }, {"_id": 1}).limit(100).to_list(length=100)
            for user in recipients:
                await NotificationService(self.db).publish(
                    user["_id"], "support_escalated", "TalentX support escalation",
                    "A candidate support issue needs TalentX admin review.",
                    "support_ticket", ObjectId(ticket_id),
                    event_key="support_escalated:" + ticket_id,
                )
        await NotificationService(self.db).publish(
            doc["candidate_id"], "support_escalated", "Support ticket escalated",
            "Your support ticket has been escalated to an administrator.",
            "support_ticket", ObjectId(ticket_id),
            event_key="candidate_support_escalated:" + ticket_id,
            tenant_id=tenant_id,
        )
        return self._as_ticket(doc)

    async def resolve(self, access_token: str, ticket_id: str, message: str,
                      *, tenant_id: ObjectId | None = None) -> SupportTicketResponse:
        if not ObjectId.is_valid(ticket_id):
            raise BadRequestException("Invalid ticket identifier")
        if tenant_id is None:
            actor = await self._platform_actor(access_token, admin=True)
            selector = {
                "_id": ObjectId(ticket_id), "status": "escalated",
                "$or": [{"destination": "talentx_support"}, {"destination": {"$exists": False}}],
            }
        else:
            actor = await self._company_actor(access_token, tenant_id, admin=True)
            selector = {
                "_id": ObjectId(ticket_id), "tenant_id": tenant_id,
                "destination": "company_hr", "status": "escalated",
            }
        from pymongo import ReturnDocument
        now = datetime.now(timezone.utc)
        doc = await self.tickets.find_one_and_update(
            selector, {"$set": {
                "status": "resolved", "resolution": message.strip(),
                "resolved_by": actor, "resolved_at": now, "updated_at": now,
            }},
            return_document=ReturnDocument.AFTER,
        )
        if doc is None:
            raise NotFoundException("Escalated ticket not found")
        await self.audit.record(AuditEvent.SUPPORT_TICKET_RESOLVED,
                                actor_id=actor, target_id=ObjectId(ticket_id), tenant_id=tenant_id)
        await NotificationService(self.db).publish(
            doc["candidate_id"], "support_resolved", "Support issue resolved",
            "An administrator resolved your support ticket.",
            "support_ticket", ObjectId(ticket_id),
            event_key="support_resolved:" + ticket_id,
            tenant_id=tenant_id,
        )
        return self._as_ticket(doc)
