"""Public job intelligence and authenticated candidate-owned suggestions."""
from app.core.exceptions import BadRequestException, NotFoundException
from app.orchestration.workflows.job_graph import (
    analyze_job, job_skill_sample, recommend_jobs,
)
from app.repositories.job_search_repository import JobSearchRepository
from app.repositories.resume_repository import ResumeRepository
from app.services.resume_service import ResumeService

MAX_SAMPLE = 100


class JobIntelligenceService:
    def __init__(self, db):
        self.jobs = JobSearchRepository(db)
        self.resumes = ResumeRepository(db)
        self.candidates = ResumeService(db)

    async def analyze(self, job_id):
        job = await self.jobs.get_published(job_id)
        if job is None:
            raise NotFoundException("Published job not found")
        return await analyze_job(job)

    async def skill_sample(self):
        criteria = self.jobs.criteria(
            q=None, location=None, skill=None, employment_type=None,
            work_mode=None, experience_years=None, organization_id=None,
        )
        jobs, total = await self.jobs.search(criteria, MAX_SAMPLE, 0)
        return await job_skill_sample(jobs, total)

    async def recommend(self, token, resume_id, limit: int):
        owner = await self.candidates._candidate(token)
        record = await self.resumes.get(owner, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        processing = record.get("processing") or {}
        if processing.get("index_status") != "indexed":
            raise BadRequestException("Process your resume before requesting recommendations")
        skills = [
            item["quote"] for item in (processing.get("profile") or {}).get("skills", [])
            if isinstance(item, dict) and isinstance(item.get("quote"), str)
            and item["quote"].strip()
        ]
        criteria = self.jobs.criteria(
            q=None, location=None, skill=None, employment_type=None,
            work_mode=None, experience_years=None, organization_id=None,
        )
        jobs, total = await self.jobs.search(criteria, MAX_SAMPLE, 0)
        return await recommend_jobs(resume_id, skills, jobs, total, limit)
