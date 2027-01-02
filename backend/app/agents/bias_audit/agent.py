"""Evidence sensitivity audit of a candidate's own advisory match preview."""
from app.core.exceptions import NotFoundException
from app.guardrails.recruitment.fairness_guard import audit_match_evidence

from app.observability.agent_metrics import monitor_agent



class BiasAuditAgent:
    def __init__(self, selection_agent, resumes, jobs):
        self.selection_agent = selection_agent
        self.resumes = resumes
        self.jobs = jobs

    @monitor_agent("bias_audit")
    async def run(self, candidate_id, resume_id, job_id):
        # Selection agent enforces resume ownership, published job and private
        # candidate-scoped vector retrieval.
        baseline = await self.selection_agent.preview(candidate_id, resume_id, job_id)
        record = await self.resumes.get(candidate_id, resume_id)
        job = await self.jobs.get_published(job_id)
        if record is None or job is None:
            raise NotFoundException("Resume or published job not found")
        return audit_match_evidence(
            baseline,
            list(job.get("required_skills") or []),
            [item["quote"] for item in record["processing"]["profile"].get("skills", [])],
            record.get("extracted_text") or "",
        )
