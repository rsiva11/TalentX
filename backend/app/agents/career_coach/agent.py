"""Candidate-owned career planning from structured, evidence-based skills."""
from app.agents.career_coach.prompts import action_for_skill
from app.agents.career_coach.schemas import CareerPlan, LearningAction, SkillGap
from app.core.exceptions import BadRequestException, NotFoundException
from app.knowledge_graph.skill_gap import classify_requirements

from app.observability.agent_metrics import monitor_agent



class CareerCoachAgent:
    def __init__(self, resumes, jobs):
        self.resumes = resumes
        self.jobs = jobs

    @monitor_agent("career_coach")
    async def plan(self, candidate_id, resume_id, job_id) -> CareerPlan:
        record = await self.resumes.get(candidate_id, resume_id)
        if record is None:
            raise NotFoundException("Resume not found")
        processing = record.get("processing") or {}
        if processing.get("index_status") != "indexed":
            raise BadRequestException("Process your resume before requesting a career plan")
        job = await self.jobs.get_published(job_id)
        if job is None:
            raise NotFoundException("Published job not found")
        required = list(job.get("required_skills") or [])
        if not required:
            raise BadRequestException("This job has no explicit skill requirements")
        if len(required) > 40:
            raise BadRequestException("Too many required skills")
        profile = processing.get("profile") or {}
        skills = [entry["quote"] for entry in profile.get("skills", [])
                  if isinstance(entry, dict) and isinstance(entry.get("quote"), str)
                  and entry["quote"].strip()]
        classified = classify_requirements(required, skills)
        gaps, actions = [], []
        for skill, matched, relation in classified:
            if relation == "direct":
                guidance = "This skill is mentioned in your resume; verify proficiency with an example."
            elif relation == "related":
                guidance = "A related skill appears in your resume; proficiency still requires verification."
            else:
                guidance = "Your resume does not document this skill; this is an evidence gap."
            gaps.append(SkillGap(required_skill=skill, evidenced_skill=matched,
                                 relationship=relation, guidance=guidance))
            if relation != "direct":
                activity, outcome = action_for_skill(skill, related=relation == "related")
                actions.append(LearningAction(
                    skill=skill,
                    priority="high" if relation == "missing" else "medium",
                    activity=activity, evidence_of_progress=outcome,
                ))
        coverage = round(
            sum(g.relationship == "direct" for g in gaps) / len(gaps), 4
        )
        actions.sort(key=lambda action: 0 if action.priority == "high" else 1)
        return CareerPlan(
            job_id=str(job_id), resume_id=str(resume_id), job_title=job["title"],
            demonstrated_skills=skills[:80], skill_gaps=gaps, actions=actions,
            coverage=coverage,
        )
