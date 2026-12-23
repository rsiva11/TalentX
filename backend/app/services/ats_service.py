"""Authenticated, candidate-owned ATS readiness reports.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import NotFoundException
from app.database.collections import CollectionName
from app.engines.ats_scoring_engine import analyze
from app.repositories.resume_repository import ResumeRepository
from app.schemas.ats_schema import ATSResult
from app.services.resume_service import ResumeService


class ATSService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.resumes = ResumeRepository(db)
        self.auth = ResumeService(db)

    async def check(self, token: str, resume_id: ObjectId, job_id: ObjectId | None) -> ATSResult:
        candidate_id = await self.auth._candidate(token)
        resume = await self.resumes.get(candidate_id, resume_id)
        if resume is None:
            raise NotFoundException("Resume not found")
        skills = None
        if job_id is not None:
            job = await self.db[CollectionName.JOBS.value].find_one({
                "_id": job_id, "status": "published",
            })
            if job is None:
                raise NotFoundException("Published job not found")
            company = await self.db[CollectionName.ORGANIZATIONS.value].find_one({
                "_id": job["tenant_id"], "status": "approved",
            }, {"_id": 1})
            if company is None:
                raise NotFoundException("Published job not found")
            skills = job.get("required_skills", [])
        return analyze(resume["extracted_text"], str(resume_id),
                       skills=skills, job_id=str(job_id) if job_id else None)
