"""Candidate-owned, advisory skill-match preview orchestration boundary."""
from app.core.exceptions import BadRequestException, NotFoundException
from app.engines.matching_engine import score_match

from app.observability.agent_metrics import monitor_agent



class CandidateSelectionAgent:
    def __init__(self, resumes, jobs, vector_store):
        self.resumes = resumes
        self.jobs = jobs
        self.vector_store = vector_store

    @monitor_agent("candidate_selection")
    async def preview(self, candidate_id, resume_id, job_id):
        record = await self.resumes.get(candidate_id, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        processing = record.get("processing") or {}
        if processing.get("index_status") != "indexed":
            raise BadRequestException("Process and index this resume before matching")
        job = await self.jobs.get_published(job_id)
        if job is None:
            raise NotFoundException("Published job not found")
        required = list(job.get("required_skills") or [])
        if len(required) > 40:
            raise BadRequestException("Job has too many required skills")
        candidate_skills = [
            item["quote"] for item in processing["profile"].get("skills", [])
        ]
        # Stored vectors are privately scoped to candidate_id, never job tenant.
        semantic = 0.0
        if required and candidate_skills:
            query = ", ".join(required)
            if len(query) > 4000:
                raise BadRequestException("Job skills query exceeds limit")
            hits = await self.vector_store.query(str(candidate_id), query, limit=5)
            # Guard source ID as well as candidate scope: other candidate-owned
            # resumes must not influence this resume's preview.
            distances = [
                max(0.0, min(1.0, 1.0 - hit["distance"]))
                for hit in hits if hit["source_id"] == str(resume_id)
                and hit["chunk_id"] == "skills"
            ]
            semantic = max(distances, default=0.0)
        return score_match(str(job_id), str(resume_id), required, candidate_skills, semantic)
