"""Candidate authentication and authorization; never expose private vectors to HR."""
from pymongo.asynchronous.database import AsyncDatabase

from app.services.resume_service import ResumeService
from app.services.bias_audit_service import BiasAuditService
from app.services.career_coach_service import CareerCoachService
from app.orchestration.workflows.matching_graph import preview_candidate_match
from app.orchestration.workflows.candidate_advisory_graph import run_candidate_advisory


class CandidateSelectionService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.resumes = ResumeService(db)

    async def preview(self, token: str, resume_id, job_id):
        candidate_id = await self.resumes._candidate(token)
        return await preview_candidate_match(self.db, candidate_id, resume_id, job_id)

    async def advisory(self, token: str, resume_id, job_id):
        """Private, candidate-only multi-agent guidance for a published job."""
        await self.resumes._candidate(token)
        return await run_candidate_advisory(
            match=lambda: self.preview(token, resume_id, job_id),
            career=lambda: CareerCoachService(self.db).plan(token, resume_id, job_id),
            audit=lambda: BiasAuditService(self.db).audit(token, resume_id, job_id),
        )
