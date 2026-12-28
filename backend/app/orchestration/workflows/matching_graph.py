"""Dependency wiring for the candidate's private job-match preview."""
from app.agents.candidate_selection import CandidateSelectionAgent
from app.database.chromadb import get_vector_store
from app.repositories.job_repository import JobRepository
from app.repositories.resume_repository import ResumeRepository


async def preview_candidate_match(db, candidate_id, resume_id, job_id):
    agent = CandidateSelectionAgent(
        resumes=ResumeRepository(db),
        jobs=JobRepository(db),
        vector_store=get_vector_store(),
    )
    return await agent.preview(candidate_id, resume_id, job_id)
