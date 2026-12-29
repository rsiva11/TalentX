"""Step 82: input validation, HR authority, preview safety and permission gating."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId
from pydantic import ValidationError

from app.agents.job_description_generator.agent import JobDescriptionGeneratorAgent
from app.agents.job_description_generator.prompts import job_generation_prompt, experience_guidance
from app.agents.job_description_generator.schemas import (
    GeneratedJobContent, JobDescriptionGenerateRequest,
)
from app.schemas.job_schema import EmploymentType, WorkMode
from app.services.job_description_service import JobDescriptionService


def request(**changes):
    data = dict(
        role="Backend Developer", salary_lpa_min=6, salary_lpa_max=10,
        experience_min_years=2, experience_max_years=4,
        location="Chennai", employment_type=EmploymentType.FULL_TIME,
        work_mode=WorkMode.HYBRID, mandatory_skills=["Python"],
    )
    data.update(changes)
    return JobDescriptionGenerateRequest(**data)


def content():
    return GeneratedJobContent(
        overview="Develop reliable backend services and maintain documented APIs.",
        responsibilities=["Implement testable APIs for business workflows.",
                          "Review logs and resolve production defects."],
        suggested_skills=["Python", "FastAPI"],
        preferred_skills=["Docker"],
        suggested_qualifications=["Relevant practical experience"],
    )


class JobDescriptionGeneratorTests(unittest.IsolatedAsyncioTestCase):
    def test_experience_guidance_changes_with_level(self):
        junior = job_generation_prompt(request(
            experience_min_years=0, experience_max_years=1,
        ))
        mid = job_generation_prompt(request(
            experience_min_years=2, experience_max_years=4,
        ))
        senior = job_generation_prompt(request(
            experience_min_years=5, experience_max_years=7,
        ))
        lead = job_generation_prompt(request(
            experience_min_years=8, experience_max_years=12,
        ))
        self.assertIn("Entry / early career", junior)
        self.assertIn("independently deliver scoped work", mid)
        self.assertIn("Senior individual contributor", senior)
        self.assertIn("Experienced lead / principal", lead)
        for prompt in (junior, mid, senior, lead):
            self.assertIn("4–7 DISTINCT", prompt)
            self.assertIn("CORE responsibility", prompt)
            self.assertIn("UNTRUSTED DATA", prompt)

    def test_wide_experience_range_keeps_minimum_accessible(self):
        guidance = experience_guidance(0, 10)
        self.assertIn("exactly 0 years", guidance)
        self.assertIn("advanced contributions only as optional", guidance)
        self.assertNotIn("Experienced lead / principal contributor:", guidance)

    async def test_gateway_receives_experience_calibrated_prompt(self):
        gateway = MagicMock()
        gateway.generate_json = AsyncMock(return_value=(content(), None))
        body = request(experience_min_years=5, experience_max_years=7)
        await JobDescriptionGeneratorAgent(gateway).generate(body)
        prompt, schema = gateway.generate_json.await_args.args
        self.assertIn("5–7 years", prompt)
        self.assertIn("Senior individual contributor", prompt)
        self.assertIs(schema, GeneratedJobContent)

    async def test_hr_fields_preserved_and_output_never_publishes(self):
        gateway = MagicMock()
        gateway.generate_json = AsyncMock(return_value=(content(), None))
        result = await JobDescriptionGeneratorAgent(gateway).generate(request())
        self.assertEqual(result.draft.required_skills, ["Python"])
        self.assertEqual(result.draft.salary_lpa_min, 6)
        self.assertEqual(result.draft.experience_max_years, 4)
        self.assertIn("Roles and Responsibilities", result.draft.description)
        self.assertTrue(result.review_required)
        self.assertFalse(hasattr(result, "status"))

    async def test_discriminatory_proposal_fails_closed(self):
        from app.inference.contracts import InvalidModelOutput
        proposal = content().model_copy(update={
            "responsibilities": ["Must be male", "Implement testable APIs."],
        })
        gateway = MagicMock()
        gateway.generate_json = AsyncMock(return_value=(proposal, None))
        with self.assertRaises(InvalidModelOutput):
            await JobDescriptionGeneratorAgent(gateway).generate(request())

    async def test_authorization_precedes_generation(self):
        service = JobDescriptionService(MagicMock())
        with (
            patch("app.services.job_description_service.resolve_tenant_context",
                  new_callable=AsyncMock, side_effect=PermissionError),
            patch("app.services.job_description_service.generate_job_description",
                  new_callable=AsyncMock) as generate,
        ):
            with self.assertRaises(PermissionError):
                await service.generate("token", ObjectId(), request())
            generate.assert_not_awaited()

    def test_invalid_salary_and_experience_ranges(self):
        with self.assertRaises(ValidationError):
            request(salary_lpa_min=11, salary_lpa_max=9)
        with self.assertRaises(ValidationError):
            request(experience_min_years=5, experience_max_years=2)

    def test_job_schema_salary_validation(self):
        from app.schemas.job_schema import JobCreate
        with self.assertRaises(ValidationError):
            JobCreate(title="Developer", description="Develop backend services with Python.",
                      location="Chennai", employment_type=EmploymentType.FULL_TIME,
                      work_mode=WorkMode.HYBRID, salary_lpa_min=15, salary_lpa_max=6)
