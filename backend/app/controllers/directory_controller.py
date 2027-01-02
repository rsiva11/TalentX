from app.services.directory_service import DirectoryService
from app.utils.responses import success_response

class DirectoryController:
    def __init__(self, service: DirectoryService):
        self.service = service

    async def companies(self, token, q, status, limit, offset):
        return success_response(await self.service.companies(token, q, status, limit, offset))

    async def users(self, token, q, account_type, limit, offset):
        return success_response(await self.service.users(token, q, account_type, limit, offset))
