"""Read-only security audit request controller."""
from app.services.audit_service import AuditService
from app.utils.responses import success_response


class AuditController:
    def __init__(self, service: AuditService):
        self.service = service

    async def list_events(self, token, *, limit, offset):
        return success_response(await self.service.list_events(token, limit=limit, offset=offset),
                                "Security audit history retrieved")
