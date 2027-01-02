"""LLM-proposed JD content with HR fields as the sole source of truth."""
import re
from app.agents.job_description_generator.prompts import job_generation_prompt
from app.agents.job_description_generator.schemas import GeneratedJobContent, GeneratedJobPreview
from app.inference.contracts import InvalidModelOutput
from app.schemas.job_schema import JobCreate

# Fail closed on common explicit discriminatory job requirements; human review remains mandatory.
UNSAFE = re.compile(
    r"\b(?:male only|female only|men only|women only|"
    r"no disabled|able.bodied only|under \d{2} years old|"
    r"must be (?:male|female)|unmarried only)\b", re.I
)

from app.observability.agent_metrics import monitor_agent



class JobDescriptionGeneratorAgent:
    def __init__(self, gateway):
        self.gateway = gateway

    @monitor_agent("job_description_generator")
    async def generate(self, body) -> GeneratedJobPreview:
        proposal, _ = await self.gateway.generate_json(
            job_generation_prompt(body), GeneratedJobContent,
        )
        if UNSAFE.search(" ".join([
            proposal.overview, *proposal.responsibilities, *proposal.suggested_skills,
            *proposal.preferred_skills, *proposal.suggested_qualifications,
        ])):
            raise InvalidModelOutput("Generated text requires manual correction")

        # Only explicitly HR-provided skills are saved as required. The model's
        # suggested skills appear in description for review, not as mandatory fields.
        def bullets(values):
            return "\n".join(f"- {item.strip()}" for item in values)

        description = (
            f"{proposal.overview.strip()}\n\n"
            f"Roles and Responsibilities:\n{bullets(proposal.responsibilities)}\n\n"
            f"Suggested Skills (confirm before making mandatory):\n"
            f"{bullets(proposal.suggested_skills) if proposal.suggested_skills else '- HR to specify'}\n\n"
            f"Preferred Skills (optional):\n"
            f"{bullets(proposal.preferred_skills) if proposal.preferred_skills else '- Not specified'}\n\n"
            f"Suggested Qualifications (review; not mandatory):\n"
            f"{bullets(proposal.suggested_qualifications) if proposal.suggested_qualifications else '- Not specified'}\n\n"
            f"Compensation: ₹{body.salary_lpa_min:g}–{body.salary_lpa_max:g} LPA "
            "(HR-provided range)."
        )
        draft = JobCreate(
            title=body.role, description=description, location=body.location,
            employment_type=body.employment_type, work_mode=body.work_mode,
            required_skills=body.mandatory_skills,
            experience_min_years=body.experience_min_years,
            experience_max_years=body.experience_max_years,
            salary_lpa_min=body.salary_lpa_min,
            salary_lpa_max=body.salary_lpa_max,
        )
        return GeneratedJobPreview(
            draft=draft, responsibilities=proposal.responsibilities,
            preferred_skills=proposal.preferred_skills,
            suggested_qualifications=proposal.suggested_qualifications,
        )
