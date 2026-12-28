"""Authentication boundary for candidate-owned bias and evidence checks."""
from app.orchestration.workflows.bias_audit_graph import audit_candidate_match
from app.services.resume_service import ResumeService


class BiasAuditService:
    def __init__(self, db):
        self.db = db
        self.resume_service = ResumeService(db)

    async def audit(self, token: str, resume_id, job_id):
        candidate_id = await self.resume_service._candidate(token)
        return await audit_candidate_match(self.db, candidate_id, resume_id, job_id)
