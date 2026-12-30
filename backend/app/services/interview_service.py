"""Interview invitations expire 24 hours after HR email delivery.""" 
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException, UnauthorizedException
from app.database.collections import CollectionName
from app.repositories.audit_repository import AuditEvent, AuditRepository
from app.repositories.interview_repository import InterviewRepository
from app.repositories.user_repository import UserRepository
from app.schemas.interview_schema import (
    InterviewFeedbackRequest, InterviewListResponse, InterviewResponse,
    InterviewScheduleRequest,
)
from app.security.jwt_manager import decode_access_token
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context
from app.services.email_service import EmailSubmissionUnknown, send_interview_invitation
from app.services.notification_service import NotificationService

WINDOW = timedelta(hours=24)


class InterviewService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.repo = InterviewRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditRepository(db)

    async def _hr(self, token: str, tenant_id: ObjectId):
        context = await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.APPLICATIONS_REVIEW,
        )
        if context.role != OrganizationRole.RECRUITER:
            raise ForbiddenException("Only HR recruiters may schedule interviews or record feedback")
        return context

    async def _org(self, token: str, tenant_id: ObjectId):
        return await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.APPLICATIONS_REVIEW,
        )

    async def _candidate(self, token: str) -> ObjectId:
        owner = decode_access_token(token)
        user = await self.users.by_id(owner)
        if user is None or user.get("is_active") is not True:
            raise UnauthorizedException()
        if user.get("account_type") != "candidate" or user.get("email_verified") is not True:
            raise ForbiddenException("Verified candidate required")
        return owner

    @staticmethod
    def utc(value: datetime) -> datetime:
        return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)

    @classmethod
    def view(cls, doc: dict, *, candidate: bool = False) -> InterviewResponse:
        data = {**doc}
        if data["status"] == "invited" and cls.utc(data["expires_at"]) <= datetime.now(timezone.utc):
            data["status"] = "missed"
        if candidate:
            # Internal recruiter evaluation is not candidate-facing.
            data.pop("feedback", None)
        return InterviewResponse.model_validate(data)

    async def schedule(self, token: str, tenant_id: ObjectId,
                       request: InterviewScheduleRequest) -> InterviewResponse:
        actor = await self._hr(token, tenant_id)
        app = await self.repo.application(tenant_id, ObjectId(request.application_id))
        if app is None:
            raise NotFoundException("Application not found")
        if app["status"] != "shortlisted":
            raise ConflictException("Only shortlisted candidates may be invited to interview")
        now = datetime.now(timezone.utc)
        if not now < request.scheduled_at < now + WINDOW:
            raise BadRequestException("Interview must be scheduled within the next 24 hours")
        candidate = await self.users.by_id(app["candidate_id"])
        if candidate is None or candidate.get("is_active") is not True or not candidate.get("email_verified"):
            raise ConflictException("Candidate account is inactive or unverified")
        org = await self.db[CollectionName.ORGANIZATIONS.value].find_one(
            {"_id": tenant_id, "status": "approved"},
        )
        if org is None:
            raise ForbiddenException()
        try:
            pending = await self.repo.create_pending(
                application=app, recruiter_id=actor.user_id,
                scheduled_at=request.scheduled_at, meeting_url=str(request.meeting_url),
                instructions=request.instructions,
            )
        except DuplicateKeyError:
            raise ConflictException("Interview invitation already exists for this application") from None
        sent_at = datetime.now(timezone.utc)
        if request.scheduled_at <= sent_at or request.scheduled_at >= sent_at + WINDOW:
            await self.repo.remove_pending(pending["_id"])
            raise ConflictException("Interview start must still fall within the 24-hour window")
        try:
            await send_interview_invitation(
                email=candidate["email"], organization_name=org["name"],
                job_title=app["job_title"], scheduled_at=request.scheduled_at.isoformat(),
                meeting_url=str(request.meeting_url),
                expires_at=(sent_at + WINDOW).isoformat(),
            )
        except EmailSubmissionUnknown:
            # An SMTP timeout or lost acknowledgement may still mean acceptance.
            await self.repo.mark_delivery_unknown(pending["_id"])
            raise
        except Exception:
            await self.repo.remove_pending(pending["_id"])
            raise
        activated = await self.repo.activate(pending["_id"], sent_at)
        if activated is None:
            raise ConflictException("Interview invitation could not be activated")
        await self.audit.record(AuditEvent.INTERVIEW_INVITED, actor_id=actor.user_id,
                                target_id=activated["_id"], tenant_id=tenant_id)
        await NotificationService(self.db).publish(
            app["candidate_id"], "interview_invitation", "Interview invitation",
            "An interview has been scheduled. Open My Interviews to see its time and 24-hour deadline.",
            "interview", activated["_id"],
            event_key="interview_invitation:" + str(activated["_id"]),
            tenant_id=tenant_id,
        )
        return self.view(activated)

    async def _candidate_doc(self, owner: ObjectId, interview_id: ObjectId) -> dict:
        doc = await self.repo.candidate_get(owner, interview_id)
        if doc is None:
            raise NotFoundException("Interview not found")
        return doc

    async def my_list(self, token: str, limit: int, offset: int) -> InterviewListResponse:
        owner = await self._candidate(token)
        items, total = await self.repo.candidate_list(owner, limit, offset)
        return InterviewListResponse(interviews=[self.view(doc, candidate=True) for doc in items],
                                     total=total, limit=limit, offset=offset)

    async def my_get(self, token: str, interview_id: ObjectId) -> InterviewResponse:
        owner = await self._candidate(token)
        return self.view(await self._candidate_doc(owner, interview_id), candidate=True)

    async def check_in(self, token: str, interview_id: ObjectId) -> InterviewResponse:
        owner = await self._candidate(token)
        doc = await self._candidate_doc(owner, interview_id)
        if doc["status"] != "invited":
            raise ConflictException("Interview cannot be checked into")
        now = datetime.now(timezone.utc)
        if now < self.utc(doc["scheduled_at"]):
            raise ConflictException("Interview has not started")
        if now >= self.utc(doc["expires_at"]):
            await self.repo.mark_missed(interview_id, now)
            raise ConflictException("24-hour interview window has expired")
        updated = await self.repo.check_in(owner, interview_id, now)
        if updated is None:
            raise ConflictException("Interview check-in changed; retry")
        await self.audit.record(AuditEvent.INTERVIEW_CHECKED_IN, actor_id=owner,
                                target_id=interview_id, tenant_id=doc["tenant_id"])
        return self.view(updated, candidate=True)

    async def organization_list(self, token: str, tenant_id: ObjectId,
                                limit: int, offset: int) -> InterviewListResponse:
        await self._org(token, tenant_id)
        items, total = await self.repo.organization_list(tenant_id, limit, offset)
        return InterviewListResponse(interviews=[self.view(doc) for doc in items],
                                     total=total, limit=limit, offset=offset)

    async def organization_get(self, token: str, tenant_id: ObjectId,
                               interview_id: ObjectId) -> InterviewResponse:
        await self._org(token, tenant_id)
        doc = await self.repo.organization_get(tenant_id, interview_id)
        if doc is None:
            raise NotFoundException("Interview not found")
        return self.view(doc)

    async def feedback(self, token: str, tenant_id: ObjectId,
                       interview_id: ObjectId, body: InterviewFeedbackRequest) -> InterviewResponse:
        actor = await self._hr(token, tenant_id)
        doc = await self.repo.organization_get(tenant_id, interview_id)
        if doc is None:
            raise NotFoundException("Interview not found")
        if doc["status"] != "checked_in":
            raise ConflictException("Candidate must check in before HR can complete the interview")
        now = datetime.now(timezone.utc)
        updated = await self.repo.complete(
            tenant_id, interview_id, actor.user_id, body.model_dump(), now,
        )
        if updated is None:
            raise ConflictException("Interview window expired or interview status changed")
        await self.audit.record(AuditEvent.INTERVIEW_FEEDBACK_RECORDED,
                                actor_id=actor.user_id, target_id=interview_id, tenant_id=tenant_id)
        return self.view(updated)
