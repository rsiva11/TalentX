"""Candidate and organization support controller; permissions remain service-owned."""
from app.services.support_service import SupportService


class SupportController:
    def __init__(self, service: SupportService):
        self.service = service

    async def invite(self, token, email, full_name):
        return await self.service.invite(token, email, full_name)

    async def activate(self, token, password):
        return await self.service.activate(token, password)

    async def open_ticket(self, token, subject, message, destination, organization_id):
        return await self.service.open_ticket(token, subject, message, destination, organization_id)

    async def my_tickets(self, token):
        return await self.service.my_tickets(token)

    async def queue(self, token, *, tenant_id=None, escalated=False):
        return await self.service.queue(token, tenant_id=tenant_id, escalated=escalated)

    async def reply(self, token, ticket_id, message, *, tenant_id=None):
        return await self.service.reply(token, ticket_id, message, tenant_id=tenant_id)

    async def escalate(self, token, ticket_id, reason, *, tenant_id=None):
        return await self.service.escalate(token, ticket_id, reason, tenant_id=tenant_id)

    async def resolve(self, token, ticket_id, message, *, tenant_id=None):
        return await self.service.resolve(token, ticket_id, message, tenant_id=tenant_id)
