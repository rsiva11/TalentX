"""Company profile request controller; policy remains in CompanyService."""
from app.services.company_service import CompanyService
from app.utils.responses import success_response


class CompanyController:
    def __init__(self, service: CompanyService):
        self.service = service

    async def get_profile(self, token, tenant_id):
        return success_response(await self.service.get_profile(token, tenant_id), "Company profile retrieved")

    async def update_profile(self, token, tenant_id, body):
        return success_response(await self.service.update_profile(token, tenant_id, body), "Company profile updated")
