"""Knowledge service presentation boundary."""
from app.utils.responses import success_response

class KnowledgeController:
    def __init__(self, service):
        self.service = service

    async def create(self, token, body):
        return success_response(await self.service.create(token, body),
                                "Knowledge entry indexed")

    async def ask(self, token, body):
        return success_response(await self.service.ask(token, body),
                                "Grounded knowledge answer")

    async def delete(self, token, doc_id):
        await self.service.delete(token, doc_id)
