"""Write-only security audit events and explicitly bounded admin reads.

Never persist passwords, JWTs, reset tokens or raw login email addresses.
"""
from datetime import datetime, timezone 
from enum import StrEnum

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


class AuditEvent(StrEnum):
    LOGIN_SUCCEEDED = "auth.login.succeeded"
    LOGIN_FAILED = "auth.login.failed"
    LOGIN_RATE_LIMITED = "auth.login.rate_limited"
    TOKEN_REFRESHED = "auth.token.refreshed"
    SESSION_REVOKED = "auth.session.revoked"
    PASSWORD_RESET_REQUESTED = "auth.password_reset.requested"
    PASSWORD_RESET_COMPLETED = "auth.password_reset.completed"
    ORGANIZATION_APPROVED = "organization.approved"
    ORGANIZATION_REJECTED = "organization.rejected"
    ADMIN_INVITATION_SENT = "organization.admin_invitation.sent"
    ORGANIZATION_ADMIN_ACTIVATED = "organization.admin.activated"
    HR_INVITATION_SENT = "hr.invitation.sent"
    HR_INVITATION_REVOKED = "hr.invitation.revoked"
    HR_INVITATION_RESENT = "hr.invitation.resent"
    HR_ACTIVATED = "hr.activated"
    DEPARTMENT_UPDATED = "department.updated"
    HR_MEMBERSHIP_UPDATED = "hr.membership.updated"
    COMPANY_PROFILE_UPDATED = "company.profile.updated"
    JOB_CREATED = "job.created"
    JOB_UPDATED = "job.updated"
    JOB_PUBLISHED = "job.published"
    JOB_CLOSED = "job.closed"
    APPLICATION_SUBMITTED = "application.submitted"
    APPLICATION_STATUS_CHANGED = "application.status.changed"
    RESUME_UPLOADED = "resume.uploaded"
    RESUME_DELETED = "resume.deleted"
    CANDIDATE_PICTURE_UPDATED = "candidate.picture.updated"
    CANDIDATE_PICTURE_DELETED = "candidate.picture.deleted"
    ASSESSMENT_CREATED = "assessment.created"
    ASSESSMENT_PUBLISHED = "assessment.published"
    ASSESSMENT_CLOSED = "assessment.closed"
    ASSESSMENT_SUBMITTED = "assessment.submitted"
    INTERVIEW_INVITED = "interview.invited"
    INTERVIEW_CHECKED_IN = "interview.checked_in"
    INTERVIEW_FEEDBACK_RECORDED = "interview.feedback.recorded"
    HIRING_RECOMMENDED = "hiring.recommended"
    HIRING_APPROVED = "hiring.approved"
    HIRING_DECLINED = "hiring.declined"
    NOTIFICATION_READ = "notification.read"
    SUPPORTER_INVITED = "supporter.invited"
    SUPPORTER_ACTIVATED = "supporter.activated"
    SUPPORT_TICKET_ANSWERED = "support.ticket.answered"
    SUPPORT_TICKET_CREATED = "support.ticket.created"
    SUPPORT_TICKET_ESCALATED = "support.ticket.escalated"
    SUPPORT_TICKET_RESOLVED = "support.ticket.resolved"


class AuditRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.AUDIT_LOGS.value]

    async def record(
        self, event: AuditEvent, *, actor_id: ObjectId | None = None,
        subject_digest: str | None = None,
        target_id: ObjectId | None = None,
        tenant_id: ObjectId | None = None,
    ) -> None:
        # Whitelisted schema: no caller-controlled metadata/secret fields.
        await self.collection.insert_one({
            "event": event.value,
            "actor_id": actor_id,
            "subject_digest": subject_digest,
            "target_id": target_id,
            "tenant_id": tenant_id,
            "occurred_at": datetime.now(timezone.utc),
        })

    async def latest(self, *, limit: int = 50, offset: int = 0, tenant_id: ObjectId | None = None) -> list[dict]:
        if not 1 <= limit <= 100 or not 0 <= offset <= 10000:
            raise ValueError("Invalid audit page")
        cursor = self.collection.find(
            {"tenant_id": tenant_id} if tenant_id is not None else {}, projection={"event": 1, "actor_id": 1, "target_id": 1,
                           "tenant_id": 1, "occurred_at": 1},
        ).sort([("occurred_at", -1), ("_id", -1)]).skip(offset).limit(limit)
        return await cursor.to_list(length=limit)
