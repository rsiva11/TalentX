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

    async def open_ticket(self, access_token: str, subject: str, message: str) -> SupportTicketResponse:
        candidate_id = decode_access_token(access_token)
        user = await self.users.find_one({"_id": candidate_id, "is_active": True,
                                          "account_type": "candidate", "email_verified": True})
        if user is None:
            raise ForbiddenException("Verified candidate account required")
        now = datetime.now(timezone.utc)
        result = await self.tickets.insert_one({
            "candidate_id": candidate_id, "subject": subject.strip(),
            "message": message.strip(), "reply": None, "status": "open",
            "created_at": now, "updated_at": now,
        })
        await NotificationService(self.db).notify_supporters(
            "New candidate support ticket", "A candidate opened a support request.",
            result.inserted_id,
        )
        return SupportTicketResponse(ticket_id=str(result.inserted_id), status="open",
                                     subject=subject.strip(), message=message.strip())

    def _as_ticket(self, document: dict) -> SupportTicketResponse:
        return SupportTicketResponse(ticket_id=str(document["_id"]),
                                     status=document["status"], subject=document["subject"],
                                     message=document["message"], reply=document.get("reply"))

    async def my_tickets(self, access_token: str) -> list[SupportTicketResponse]:
        user_id = decode_access_token(access_token)
        user = await self.users.find_one({"_id": user_id, "is_active": True,
                                          "account_type": "candidate", "email_verified": True})
        if not user:
            raise ForbiddenException("Candidate account required")
        docs = await self.tickets.find({"candidate_id": user_id}).sort("created_at", -1).to_list(length=100)
        return [self._as_ticket(doc) for doc in docs]

    async def queue(self, access_token: str) -> list[SupportQueueItem]:
        await require_platform_permission_for_user(
            self.db, access_token, Permission.SUPPORT_TICKETS_READ,
        )
        docs = await self.tickets.find({}).sort("created_at", -1).to_list(length=100)
        return [SupportQueueItem(**self._as_ticket(doc).model_dump(),
                                 candidate_id=str(doc["candidate_id"])) for doc in docs]

    async def reply(self, access_token: str, ticket_id: str, message: str) -> SupportTicketResponse:
        supporter_id = await require_platform_permission_for_user(
            self.db, access_token, Permission.SUPPORT_TICKETS_REPLY,
        )
        if not ObjectId.is_valid(ticket_id):
            raise BadRequestException("Invalid ticket identifier")
        from pymongo import ReturnDocument
        doc = await self.tickets.find_one_and_update(
            {"_id": ObjectId(ticket_id), "status": "open"},
            {"$set": {"status": "answered", "reply": message.strip(),
                      "answered_by": supporter_id, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )
        if not doc:
            raise NotFoundException("Open support ticket not found")
        await self.audit.record(AuditEvent.SUPPORT_TICKET_ANSWERED, actor_id=supporter_id, target_id=ObjectId(ticket_id))
        await NotificationService(self.db).publish(
            doc["candidate_id"], "support_reply", "Support ticket answered",
            "TalentX support replied to your ticket.",
            "support_ticket", ObjectId(ticket_id),
            event_key="support_reply:" + ticket_id,
        )
        return self._as_ticket(doc)
