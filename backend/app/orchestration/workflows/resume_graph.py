"""Explicit orchestration boundary for candidate-owned resume processing.

Other agents may consume profile data only through separately authorized services.
"""
from app.agents.resume_processing.agent import ResumeProcessingAgent
from app.database.chromadb import get_vector_store
from app.inference.client import local_inference
from app.repositories.resume_repository import ResumeRepository
from app.repositories.user_repository import UserRepository


async def process_candidate_resume(db, candidate_id, resume_id):
    """Extract -> evidence-check -> persist -> private BGE index."""
    agent = ResumeProcessingAgent(
        repository=ResumeRepository(db),
        gateway=local_inference(),
        vector_store=get_vector_store(),
    )
    user = await UserRepository(db).by_id(candidate_id)
    known_name = (user or {}).get("full_name") or ""
    return await agent.run(candidate_id, resume_id, known_name=known_name if isinstance(known_name, str) else "")
