"""Bias audit dependency wiring; independent of HTTP and authentication."""
from app.agents.bias_audit import BiasAuditAgent
from app.agents.candidate_selection import CandidateSelectionAgent
from app.database.chromadb import get_vector_store
from app.repositories.job_repository import JobRepository
from app.repositories.resume_repository import ResumeRepository


async def audit_candidate_match(db, candidate_id, resume_id, job_id):
    resumes = ResumeRepository(db)
    jobs = JobRepository(db)
    selection = CandidateSelectionAgent(resumes, jobs, get_vector_store())
    return await BiasAuditAgent(selection, resumes, jobs).run(
        candidate_id, resume_id, job_id
    )
