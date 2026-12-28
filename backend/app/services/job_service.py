"""Tenant-authorized job creation, editing, publishing and closing.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import BadRequestException, ConflictException, NotFoundException
from app.repositories.audit_repository import AuditRepository, AuditEvent
from app.repositories.job_repository import JobRepository
from app.schemas.job_schema import (
    JobCreate, JobListResponse, JobResponse, JobStatus, JobUpdate, JobFields,
)
from app.security.rbac import Permission
from app.security.tenant_context import resolve_tenant_context


class JobService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.jobs = JobRepository(db)
        self.audit = AuditRepository(db)

    async def _actor(self, token: str, tenant_id: ObjectId):
        return await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.JOBS_MANAGE,
        )

    async def create(self, token: str, tenant_id: ObjectId, body: JobCreate) -> JobResponse:
        actor = await self._actor(token, tenant_id)
        doc = await self.jobs.create(tenant_id, actor.user_id, body.model_dump(mode="json"))
        await self.audit.record(AuditEvent.JOB_CREATED, actor_id=actor.user_id,
                                target_id=doc["_id"], tenant_id=tenant_id)
        return JobResponse.model_validate(doc)

    async def get(self, token: str, tenant_id: ObjectId, job_id: ObjectId) -> JobResponse:
        await self._actor(token, tenant_id)
        doc = await self.jobs.get(tenant_id, job_id)
        if doc is None:
            raise NotFoundException("Job not found")
        return JobResponse.model_validate(doc)

    async def list(self, token: str, tenant_id: ObjectId,
                   status: JobStatus | None, limit: int, offset: int) -> JobListResponse:
        await self._actor(token, tenant_id)
        docs, count = await self.jobs.list(tenant_id, status, limit, offset)
        return JobListResponse(
            jobs=[JobResponse.model_validate(doc) for doc in docs],
            total=count, limit=limit, offset=offset,
        )

    async def edit(self, token: str, tenant_id: ObjectId, job_id: ObjectId,
                   body: JobUpdate) -> JobResponse:
        actor = await self._actor(token, tenant_id)
        changes = body.model_dump(exclude_unset=True, mode="json")
        if not changes:
            raise BadRequestException("No job fields supplied")
        if any(value is None for field, value in changes.items()
               if field not in ("experience_max_years",)):
            raise BadRequestException("Only maximum experience may be cleared")
        current = await self.jobs.get(tenant_id, job_id)
        if current is None:
            raise NotFoundException("Job not found")
        if current["status"] == JobStatus.CLOSED.value:
            raise ConflictException("Closed jobs cannot be edited")
        candidate = {key: current.get(key) for key in JobFields.model_fields}
        candidate.update(changes)
        # Full validation also prevents incompatible partial experience updates.
        JobFields.model_validate(candidate)
        updated = await self.jobs.edit(tenant_id, job_id, changes)
        if updated is None:
            raise ConflictException("Job status changed; retry")
        await self.audit.record(AuditEvent.JOB_UPDATED, actor_id=actor.user_id,
                                target_id=job_id, tenant_id=tenant_id)
        return JobResponse.model_validate(updated)

    async def publish(self, token: str, tenant_id: ObjectId, job_id: ObjectId) -> JobResponse:
        actor = await self._actor(token, tenant_id)
        current = await self.jobs.get(tenant_id, job_id)
        if current is None:
            raise NotFoundException("Job not found")
        if current["status"] != JobStatus.DRAFT.value:
            raise ConflictException("Only draft jobs can be published")
        JobFields.model_validate({key: current[key] for key in JobFields.model_fields})
        updated = await self.jobs.transition(
            tenant_id, job_id, JobStatus.DRAFT, JobStatus.PUBLISHED,
        )
        if updated is None:
            raise ConflictException("Job status changed; retry")
        await self.audit.record(AuditEvent.JOB_PUBLISHED, actor_id=actor.user_id,
                                target_id=job_id, tenant_id=tenant_id)
        return JobResponse.model_validate(updated)

    async def close(self, token: str, tenant_id: ObjectId, job_id: ObjectId) -> JobResponse:
        actor = await self._actor(token, tenant_id)
        current = await self.jobs.get(tenant_id, job_id)
        if current is None:
            raise NotFoundException("Job not found")
        if current["status"] != JobStatus.PUBLISHED.value:
            raise ConflictException("Only published jobs can be closed")
        updated = await self.jobs.transition(
            tenant_id, job_id, JobStatus.PUBLISHED, JobStatus.CLOSED,
        )
        if updated is None:
            raise ConflictException("Job status changed; retry")
        await self.audit.record(AuditEvent.JOB_CLOSED, actor_id=actor.user_id,
                                target_id=job_id, tenant_id=tenant_id)
        return JobResponse.model_validate(updated)
