"""Resume builder transport-to-service controller."""
from app.services.resume_builder_service import ResumeBuilderService


class ResumeBuilderController:
    def __init__(self, service: ResumeBuilderService):
        self.service = service

    async def templates(self, token):
        return await self.service.templates(token)

    async def download_template(self, token, template_id, format):
        return await self.service.download_template(token, template_id, format)

    async def save(self, token, body, draft_id=None):
        return await self.service.save(token, body, draft_id)

    async def list(self, token):
        return await self.service.list(token)

    async def get(self, token, draft_id):
        return await self.service.get(token, draft_id)

    async def export(self, token, draft_id, format):
        return await self.service.export(token, draft_id, format)
