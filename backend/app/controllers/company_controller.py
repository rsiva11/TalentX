"""Company profile request controller; policy remains in CompanyService."""
from app.services.company_service import CompanyService


class CompanyController:
    def __init__(self, service: CompanyService):
        self.service = service

    async def get_profile(self, token, tenant_id):
        return await self.service.get_profile(token, tenant_id)

    async def update_profile(self, token, tenant_id, body):
        return await self.service.update_profile(token, tenant_id, body)
