"""Authenticate candidate and reuse existing ATS and career analysis services."""
from app.agents.resume_intelligence.prompts import classify_topic
from app.core.exceptions import BadRequestException, NotFoundException
from app.engines.ats_scoring_engine import analyze
from app.orchestration.workflows.resume_intelligence_graph import answer_resume_question
from app.repositories.job_search_repository import JobSearchRepository
from app.repositories.resume_repository import ResumeRepository
from app.services.career_coach_service import CareerCoachService
from app.services.resume_service import ResumeService


class ResumeIntelligenceService:
    def __init__(self, db):
        self.auth = ResumeService(db)
        self.resumes = ResumeRepository(db)
        self.jobs = JobSearchRepository(db)
        self.career = CareerCoachService(db)

    async def chat(self, token, resume_id, body):
        # Verify identity and owner-scoped resume BEFORE any job lookup or analysis.
        owner = await self.auth._candidate(token)
        record = await self.resumes.get(owner, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        job_id = body.job_id
        job_oid = None
        skills = None
        if job_id:
            from bson import ObjectId
            job_oid = ObjectId(job_id)
            job = await self.jobs.get_published(job_oid)
            if job is None:
                raise NotFoundException("Published job not found")
            skills = list(job.get("required_skills") or [])
        ats = analyze(
            record.get("extracted_text") or "",
            str(resume_id), skills=skills, job_id=job_id,
        )
        topic = classify_topic(body.question)
        career_plan = None
        if topic == "upskilling" and job_oid is not None:
            processing = record.get("processing") or {}
            if processing.get("index_status") != "indexed":
                raise BadRequestException("Process your resume before requesting a job-specific learning plan")
            career_plan = await self.career.plan(token, resume_id, job_oid)
        return await answer_resume_question(
            body.question, resume_id=resume_id, job_id=job_id,
            ats=ats, career_plan=career_plan,
        )
