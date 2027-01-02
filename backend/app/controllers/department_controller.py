from app.services.department_service import DepartmentService
from app.utils.responses import success_response

class DepartmentController:
    def __init__(self, service: DepartmentService):
        self.service = service

    async def list(self, token, tenant):
        return success_response(await self.service.list(token, tenant))

    async def create(self, token, tenant, body):
        return success_response(await self.service.create(token, tenant, body))

    async def update(self, token, tenant, department, body):
        return success_response(await self.service.update(token, tenant, department, body))
