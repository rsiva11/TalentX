"""Generation is separate from job persistence and publication."""
from app.agents.job_description_generator import JobDescriptionGeneratorAgent
from app.inference.client import local_inference

async def generate_job_description(body):
    return await JobDescriptionGeneratorAgent(local_inference()).generate(body)
