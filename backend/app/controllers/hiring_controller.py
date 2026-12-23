"""Hiring API controller, with service-owned authorization."""
from app.services.hiring_service import HiringService 


class HiringController:
    def __init__(self, service: HiringService):
        self.service = service

    async def recommend(self, token, tenant_id, body):
        return await self.service.recommend(token, tenant_id, body)

    async def list(self, token, tenant_id, status_filter, limit, offset):
        return await self.service.list(token, tenant_id, status_filter, limit, offset)

    async def get(self, token, tenant_id, hiring_id):
        return await self.service.get(token, tenant_id, hiring_id)

    async def decide(self, token, tenant_id, hiring_id, body):
        return await self.service.decide(token, tenant_id, hiring_id, body)

    async def candidate_decision(self, token, application_id):
        return await self.service.candidate_decision(token, application_id)
