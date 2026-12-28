"""Focused tests: documented gaps, private scope and unprocessed resume."""
import unittest
from unittest.mock import AsyncMock
from bson import ObjectId
from app.agents.career_coach.agent import CareerCoachAgent
from app.core.exceptions import BadRequestException


class CareerCoachTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.owner, self.resume, self.job = ObjectId(), ObjectId(), ObjectId()
        self.resumes, self.jobs = AsyncMock(), AsyncMock()
        self.resumes.get.return_value = {
            "processing": {"index_status": "indexed", "profile": {
                "skills": [{"quote": "Python"}],
            }},
        }
        self.jobs.get_published.return_value = {
            "title": "Backend Engineer",
            "required_skills": ["Python", "Django", "Rust"],
        }

    async def test_direct_related_missing_prioritized(self):
        plan = await CareerCoachAgent(self.resumes, self.jobs).plan(
            self.owner, self.resume, self.job,
        )
        self.resumes.get.assert_awaited_once_with(self.owner, self.resume)
        self.assertEqual([gap.relationship for gap in plan.skill_gaps],
                         ["direct", "related", "missing"])
        self.assertEqual([action.skill for action in plan.actions], ["Rust", "Django"])
        self.assertAlmostEqual(plan.coverage, 1 / 3, places=4)
        self.assertTrue(plan.advisory_only)

    async def test_unprocessed_resume_rejected(self):
        self.resumes.get.return_value = {"processing": {"index_status": "pending"}}
        with self.assertRaises(BadRequestException):
            await CareerCoachAgent(self.resumes, self.jobs).plan(
                self.owner, self.resume, self.job,
            )
        self.jobs.get_published.assert_not_awaited()
