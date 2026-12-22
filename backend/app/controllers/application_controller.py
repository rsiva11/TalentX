"""Candidate-facing application controller."""
from bson import ObjectId

from app.schemas.application_schema import ApplicationSubmit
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
