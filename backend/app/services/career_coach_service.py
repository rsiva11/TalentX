"""Authenticate candidate and protect private resume data."""
from app.orchestration.workflows.career_graph import create_career_plan
from app.services.resume_service import ResumeService


class CareerCoachService:
    def __init__(self, db):
        self.db = db
        self.resume_service = ResumeService(db)

    async def plan(self, token, resume_id, job_id):
        candidate_id = await self.resume_service._candidate(token)
        return await create_career_plan(self.db, candidate_id, resume_id, job_id)
