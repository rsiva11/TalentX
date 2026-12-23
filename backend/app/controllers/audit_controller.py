"""Read-only security audit request controller."""
from app.services.audit_service import AuditService


class AuditController:
    def __init__(self, service: AuditService):
        self.service = service

    async def list_events(self, token, *, limit, offset):
        return await self.service.list_events(token, limit=limit, offset=offset)
