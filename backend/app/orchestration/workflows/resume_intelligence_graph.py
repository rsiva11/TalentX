"""Resume intelligence answer assembly; persistence and authorization in service."""
from app.agents.resume_intelligence import ResumeIntelligenceAgent

async def answer_resume_question(question, *, resume_id, job_id, ats, career_plan=None):
    return ResumeIntelligenceAgent.reply(
        question, resume_id=str(resume_id),
        job_id=str(job_id) if job_id is not None else None,
        ats=ats, career_plan=career_plan,
    )
