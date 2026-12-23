"""Job lifecycle controller returning standard TalentX API envelopes."""
from bson import ObjectId

from app.schemas.job_schema import JobCreate, JobStatus, JobUpdate
from app.services.job_service import JobService
from app.utils.responses import success_response

 
class JobController:
    def __init__(self, service: JobService):
        self.service = service

    async def create(self, token: str, tenant_id: ObjectId, body: JobCreate):
        return success_response(await self.service.create(token, tenant_id, body), "Job draft created")

    async def get(self, token: str, tenant_id: ObjectId, job_id: ObjectId):
        return success_response(await self.service.get(token, tenant_id, job_id), "Job retrieved")

    async def list(self, token: str, tenant_id: ObjectId,
                   status: JobStatus | None, limit: int, offset: int):
        return success_response(await self.service.list(token, tenant_id, status, limit, offset),
                                "Organization jobs retrieved")

    async def edit(self, token: str, tenant_id: ObjectId, job_id: ObjectId, body: JobUpdate):
        return success_response(await self.service.edit(token, tenant_id, job_id, body), "Job updated")

    async def publish(self, token: str, tenant_id: ObjectId, job_id: ObjectId):
        return success_response(await self.service.publish(token, tenant_id, job_id), "Job published")

    async def close(self, token: str, tenant_id: ObjectId, job_id: ObjectId):
        return success_response(await self.service.close(token, tenant_id, job_id), "Job closed")
