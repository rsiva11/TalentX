"""Thin job-intelligence workflow; persistence and authorization remain in services."""
from app.agents.job_intelligence import JobIntelligenceAgent

async def analyze_job(job: dict):
    return JobIntelligenceAgent.analyze(job)

async def job_skill_sample(jobs: list[dict], available: int):
    return JobIntelligenceAgent.sample(jobs, available)

async def recommend_jobs(resume_id, skills: list[str], jobs: list[dict],
                         available: int, limit: int):
    return JobIntelligenceAgent.suggestions(resume_id, skills, jobs, available, limit)
