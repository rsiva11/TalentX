"""Company profile request controller; policy remains in CompanyService."""
from app.services.company_service import CompanyService


class CompanyController:
    def __init__(self, service: CompanyService):
        self.service = service

    async def get_profile(self, token, tenant_id):
        return await self.service.get_profile(token, tenant_id)

    async def update_profile(self, token, tenant_id, body):
        return await self.service.update_profile(token, tenant_id, body)

    async def list_employees(self, token, tenant_id, limit, offset):
        return await self.service.list_employees(token, tenant_id, limit, offset)

    async def change_employee_status(self, token, tenant_id, employee_id, request):
        return await self.service.change_employee_status(token, tenant_id, employee_id, request)
