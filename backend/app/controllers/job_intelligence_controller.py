"""Presentation boundary for job intelligence."""
from app.utils.responses import success_response

class JobIntelligenceController:
    def __init__(self, service):
        self.service = service

    async def analyze(self, job_id):
        return success_response(await self.service.analyze(job_id), "Published job skill analysis")

    async def analyze_organization_job(self, token, tenant_id, job_id):
        return success_response(
            await self.service.analyze_organization_job(token, tenant_id, job_id),
            "Organization job skill analysis",
        )

    async def sample(self):
        return success_response(await self.service.skill_sample(), "Sampled TalentX job skill frequencies")

    async def recommend(self, token, resume_id, limit):
        return success_response(
            await self.service.recommend(token, resume_id, limit),
            "Candidate-owned job suggestions",
        )
