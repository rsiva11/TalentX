"""Candidate resume API controller.""" 
from bson import ObjectId

from app.services.resume_service import ResumeService
from app.utils.responses import success_response


class ResumeController:
    def __init__(self, service: ResumeService):
        self.service = service

    async def upload(self, token: str, file):
        return success_response(await self.service.upload(token, file), "Resume uploaded and extracted")

    async def list(self, token: str, limit: int, offset: int):
        return success_response(await self.service.list(token, limit, offset), "Candidate resumes retrieved")

    async def get(self, token: str, resume_id: ObjectId):
        return success_response(await self.service.get(token, resume_id), "Candidate resume retrieved")

    async def delete(self, token: str, resume_id: ObjectId):
        await self.service.delete(token, resume_id)

    async def download(self, token: str, resume_id: ObjectId):
        return await self.service.download(token, resume_id)

    async def process(self, token: str, resume_id: ObjectId):
        return success_response(
            await self.service.process(token, resume_id), "Resume processed and indexed"
        )
