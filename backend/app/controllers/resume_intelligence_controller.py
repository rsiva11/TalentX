"""Candidate chatbot response boundary."""
from app.utils.responses import success_response

class ResumeIntelligenceController:
    def __init__(self, service):
        self.service = service

    async def chat(self, token, resume_id, body):
        return success_response(await self.service.chat(token, resume_id, body),
                                "Private resume intelligence guidance")
