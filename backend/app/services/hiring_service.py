"""Human-in-the-loop hiring approvals; HR recommends, company admin decides.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.guardrails.recruitment.human_approval_guard import (
    require_independent_reviewer, require_bound_interview, require_reason,
)
from app.security.candidate_access import require_candidate
from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException, UnauthorizedException
from app.repositories.audit_repository import AuditEvent, AuditRepository
from app.repositories.hiring_repository import HiringRepository
from app.repositories.user_repository import UserRepository
from app.schemas.hiring_schema import (
    HiringCandidateResponse, HiringDecisionRequest, HiringQueueResponse,
    HiringRecommendationRequest, HiringReviewResponse, HiringStatus,
)
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context
from app.services.notification_service import NotificationService


class HiringService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.repo = HiringRepository(db)
        self.users = UserRepository(db)
        self.audit = AuditRepository(db)

    async def _organization(self, token: str, tenant_id: ObjectId):
        return await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.APPLICATIONS_REVIEW,
        )

    async def recommend(self, token: str, tenant_id: ObjectId,
                        body: HiringRecommendationRequest) -> HiringReviewResponse:
        actor = await self._organization(token, tenant_id)
        if actor.role != OrganizationRole.RECRUITER:
            raise ForbiddenException("HR recruiter role required to recommend hiring")
        app = await self.repo.application(tenant_id, ObjectId(body.application_id))
        if app is None:
            raise NotFoundException("Application not found")
        if app.get("status") != "shortlisted":
            raise ConflictException("Only shortlisted applications may be recommended")
        interview = await self.repo.completed_interview(tenant_id, app["_id"])
        if interview is None:
            raise ConflictException("Completed interview with proceed recommendation required")
        require_bound_interview(app, interview)
        require_reason(body.justification)
        try:
            record = await self.repo.recommend(app, interview, actor.user_id, body.justification)
        except DuplicateKeyError:
            raise ConflictException("A hiring recommendation already exists for this application") from None
        await self.audit.record(AuditEvent.HIRING_RECOMMENDED, actor_id=actor.user_id,
                                target_id=record["_id"], tenant_id=tenant_id)
        await NotificationService(self.db).notify_admins(
            tenant_id, "hiring_recommendation", "Hiring approval requested",
            "An HR recruiter submitted a candidate hiring recommendation for review.",
            "hiring", record["_id"], "hiring_recommendation:" + str(record["_id"]),
        )
        return HiringReviewResponse.model_validate(record)

    async def list(self, token: str, tenant_id: ObjectId, status: HiringStatus | None,
                   limit: int, offset: int) -> HiringQueueResponse:
        await self._organization(token, tenant_id)
        records, total = await self.repo.list(
            tenant_id, status.value if status else None, limit, offset,
        )
        return HiringQueueResponse(
            items=[HiringReviewResponse.model_validate(r) for r in records],
            total=total, limit=limit, offset=offset,
        )

    async def get(self, token: str, tenant_id: ObjectId,
                  hiring_id: ObjectId) -> HiringReviewResponse:
        await self._organization(token, tenant_id)
        record = await self.repo.get(tenant_id, hiring_id)
        if record is None:
            raise NotFoundException("Hiring recommendation not found")
        return HiringReviewResponse.model_validate(record)

    async def decide(self, token: str, tenant_id: ObjectId, hiring_id: ObjectId,
                     body: HiringDecisionRequest) -> HiringReviewResponse:
        actor = await self._organization(token, tenant_id)
        if actor.role != OrganizationRole.ORGANIZATION_ADMIN:
            raise ForbiddenException("Company admin approval is required")
        if body.decision not in (HiringStatus.APPROVED, HiringStatus.DECLINED):
            raise ConflictException("Decision must be approved or declined")
        existing = await self.repo.get(tenant_id, hiring_id)
        if existing is None:
            raise NotFoundException("Hiring recommendation not found")
        require_independent_reviewer(existing, actor.user_id)
        application = await self.repo.application(tenant_id, existing["application_id"])
        if application is None or application.get("status") != "shortlisted":
            raise ConflictException("Application is no longer eligible for hiring approval")
        if any(existing.get(key) != application.get(key) for key in ("tenant_id", "job_id", "candidate_id")):
            raise ConflictException("Hiring evidence no longer matches application")
        interview = await self.repo.interview(tenant_id, existing["interview_id"])
        require_bound_interview(application, interview)
        require_reason(body.reason)
        require_reason(existing.get("justification"))
        updated = await self.repo.decide(
            tenant_id, hiring_id, actor.user_id, body.decision.value, body.reason, expected=existing,
        )
        if updated is None:
            raise ConflictException("Recommendation already decided or changed")
        event = (AuditEvent.HIRING_APPROVED if body.decision == HiringStatus.APPROVED
                 else AuditEvent.HIRING_DECLINED)
        await self.audit.record(event, actor_id=actor.user_id,
                                target_id=hiring_id, tenant_id=tenant_id)
        await NotificationService(self.db).publish(
            updated["candidate_id"], "hiring_decision", "Hiring decision available",
            "A final hiring decision is available for your job application.",
            "application", updated["application_id"],
            event_key="hiring_decision:" + str(updated["_id"]),
            tenant_id=tenant_id,
        )
        return HiringReviewResponse.model_validate(updated)

    async def candidate_decision(self, token: str,
                                 application_id: ObjectId) -> HiringCandidateResponse:
        user_id = await require_candidate(token, self.users)
        result = await self.repo.candidate_decision(user_id, application_id)
        if result is None:
            raise NotFoundException("No final hiring decision available")
        return HiringCandidateResponse(
            application_id=str(result["application_id"]), job_id=str(result["job_id"]),
            status=result["status"], decided_at=result["decided_at"],
        )
