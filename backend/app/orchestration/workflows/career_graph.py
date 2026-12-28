"""Career coach dependency wiring; authorization belongs to service."""
from app.agents.career_coach import CareerCoachAgent
from app.repositories.job_repository import JobRepository
from app.repositories.resume_repository import ResumeRepository


async def create_career_plan(db, candidate_id, resume_id, job_id):
    return await CareerCoachAgent(
        resumes=ResumeRepository(db), jobs=JobRepository(db),
    ).plan(candidate_id, resume_id, job_id)
