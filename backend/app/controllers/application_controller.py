"""Candidate-facing application controller."""
from bson import ObjectId

from app.schemas.application_schema import ApplicationSubmit, ApplicationStatus, ApplicationStatusChange
from app.services.application_service import ApplicationService 
from app.utils.responses import success_response


class ApplicationController:
    def __init__(self, service: ApplicationService):
        self.service = service

    async def submit(self, token: str, job_id: ObjectId, body: ApplicationSubmit):
        return success_response(
            await self.service.submit(token, job_id, body), "Job application submitted",
        )

    async def mine(self, token: str, limit: int, offset: int):
        return success_response(
            await self.service.mine(token, limit, offset), "Applications retrieved",
        )

    async def get_mine(self, token: str, application_id: ObjectId):
        return success_response(
            await self.service.get_mine(token, application_id), "Application retrieved",
        )

    async def organization_list(self, token: str, tenant_id: ObjectId,
                                job_id: ObjectId | None, status: ApplicationStatus | None,
                                limit: int, offset: int):
        return success_response(
            await self.service.organization_applications(
                token, tenant_id, job_id, status, limit, offset,
            ), "Organization applications retrieved",
        )

    async def organization_get(self, token: str, tenant_id: ObjectId, application_id: ObjectId):
        return success_response(
            await self.service.organization_application(token, tenant_id, application_id),
            "Organization application retrieved",
        )

    async def update_status(self, token: str, tenant_id: ObjectId,
                            application_id: ObjectId, body: ApplicationStatusChange):
        return success_response(
            await self.service.update_status(token, tenant_id, application_id, body),
            "Application status updated",
        )
