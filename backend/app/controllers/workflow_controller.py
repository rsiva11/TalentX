"""HTTP serialization boundary for workflow services."""
from app.utils.responses import success_response


class WorkflowController:
    def __init__(self, service):
        self.service = service

    async def start(self, token, tenant_id, application_id):
        return success_response(
            await self.service.start(token, tenant_id, application_id),
            "Recruitment evidence workflow paused for review",
        )

    async def get(self, token, tenant_id, thread_id):
        return success_response(
            await self.service.get(token, tenant_id, thread_id),
            "Workflow execution status",
        )

    async def review(self, token, tenant_id, thread_id, decision):
        return success_response(
            await self.service.review(token, tenant_id, thread_id, decision),
            "Human review recorded; no automated hiring action",
        )

    async def cancel(self, token, tenant_id, thread_id):
        return success_response(
            await self.service.cancel(token, tenant_id, thread_id),
            "Paused workflow cancelled",
        )

    async def recover(self, token, tenant_id, thread_id):
        return success_response(
            await self.service.recover(token, tenant_id, thread_id),
            "Workflow checkpoint inspected for recovery",
        )
