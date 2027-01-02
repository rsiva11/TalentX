"""Explainable job analysis and candidate-owned skill-based recommendations."""
from collections import Counter
from app.agents.job_intelligence.schemas import (
    CandidateJobSuggestion, CandidateJobSuggestions, JobSkillInsight,
    JobSkillSample, SkillFrequency,
)
from app.knowledge_graph.skill_extractor import extract_job_skills
from app.knowledge_graph.skill_gap import classify_requirements
from app.knowledge_graph.skill_matching import normalize_skill

from app.observability.agent_metrics import monitor_agent



class JobIntelligenceAgent:
    @staticmethod
    @monitor_agent("job_intelligence")
    def analyze(job: dict) -> JobSkillInsight:
        declared = list(job.get("required_skills") or [])[:40]
        extracted = extract_job_skills(job.get("description") or "")
        declaration_keys = {normalize_skill(s) for s in declared}
        extracted_keys = {normalize_skill(s) for s in extracted}
        mentioned = [s for s in extracted if normalize_skill(s) not in declaration_keys]
        not_mentioned = [s for s in declared if normalize_skill(s) not in extracted_keys]
        guidance = []
        if mentioned:
            guidance.append("Review whether skills mentioned in the description should be explicit requirements.")
        if not_mentioned:
            guidance.append("Clarify where the declared skills are used in the job description.")
        if not declared:
            guidance.append("Specify job-relevant required skills for consistent candidate guidance.")
        return JobSkillInsight(
            job_id=str(job["_id"]), title=job["title"],
            declared_skills=declared, description_skills=extracted,
            mentioned_not_declared=mentioned, declared_not_mentioned=not_mentioned,
            suggestions=guidance,
        )

    @staticmethod
    @monitor_agent("job_intelligence")
    def sample(jobs: list[dict], available: int) -> JobSkillSample:
        counts = Counter()
        for job in jobs:
            # Count each skill once per job, not its number of mentions.
            keys = {normalize_skill(s) for s in job.get("required_skills") or []
                    if isinstance(s, str) and s.strip()}
            counts.update(keys)
        items = [SkillFrequency(skill=skill, job_count=count)
                 for skill, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:30]]
        return JobSkillSample(
            sampled_jobs=len(jobs), available_jobs=available,
            truncated=available > len(jobs), skills=items,
        )

    @staticmethod
    @monitor_agent("job_intelligence")
    def suggestions(resume_id, candidate_skills: list[str], jobs: list[dict],
                    available: int, limit: int) -> CandidateJobSuggestions:
        ranked = []
        for job in jobs:
            requirements = classify_requirements(
                list(job.get("required_skills") or [])[:40], candidate_skills
            )
            if not requirements:
                continue
            direct = [skill for skill, _, relation in requirements if relation == "direct"]
            related = [skill for skill, _, relation in requirements if relation == "related"]
            missing = [skill for skill, _, relation in requirements if relation == "missing"]
            # Related technology is a learning bridge, not established proficiency.
            coverage = round(len(direct) / len(requirements), 4)
            ranked.append(CandidateJobSuggestion(
                job_id=str(job["_id"]), title=job["title"],
                company_name=job["company_name"],
                skills_matched=direct, related_skills=related,
                skills_not_documented=missing, documented_coverage=coverage,
            ))
        ranked.sort(key=lambda s: (-s.documented_coverage,
                                   -len(s.related_skills), s.job_id))
        return CandidateJobSuggestions(
            resume_id=str(resume_id), sampled_jobs=len(jobs),
            available_jobs=available, suggestions=ranked[:limit],
        )
