"""ATS scoring request controller."""
from app.services.ats_service import ATSService


class ATSController:
    def __init__(self, service: ATSService):
        self.service = service

    async def check(self, token, resume_id, job_id=None):
        return await self.service.check(token, resume_id, job_id)
