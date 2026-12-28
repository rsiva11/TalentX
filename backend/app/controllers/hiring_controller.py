"""Hiring API controller, with service-owned authorization."""
from app.services.hiring_service import HiringService 
from app.utils.responses import success_response


class HiringController:
    def __init__(self, service: HiringService):
        self.service = service

    async def recommend(self, token, tenant_id, body):
        return success_response(await self.service.recommend(token, tenant_id, body), "Hiring recommendation submitted for company approval")

    async def list(self, token, tenant_id, status_filter, limit, offset):
        return success_response(await self.service.list(token, tenant_id, status_filter, limit, offset))

    async def get(self, token, tenant_id, hiring_id):
        return success_response(await self.service.get(token, tenant_id, hiring_id))

    async def decide(self, token, tenant_id, hiring_id, body):
        return success_response(await self.service.decide(token, tenant_id, hiring_id, body), "Company hiring decision recorded")

    async def candidate_decision(self, token, application_id):
        return success_response(await self.service.candidate_decision(token, application_id))
