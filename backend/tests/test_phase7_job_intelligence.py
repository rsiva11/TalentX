"""Focused offline coverage for skill extraction, sampling and ownership."""
import unittest
from unittest.mock import AsyncMock, MagicMock

from bson import ObjectId
from app.agents.job_intelligence.agent import JobIntelligenceAgent
from app.knowledge_graph.skill_extractor import extract_job_skills
from app.services.job_intelligence_service import JobIntelligenceService

class JobIntelligenceTests(unittest.TestCase):
    def test_whole_word_extraction_and_skill_review(self):
        job = {"_id": ObjectId(), "title": "Backend Engineer",
               "description": "Build Python and FastAPI services; JavaScript optional.",
               "required_skills": ["Python", "SQL"]}
        report = JobIntelligenceAgent.analyze(job)
        self.assertIn("FastAPI", report.mentioned_not_declared)
        self.assertIn("SQL", report.declared_not_mentioned)
        self.assertNotIn("Java", extract_job_skills("JavaScript, Node.js"))
    
    def test_sample_counts_once_per_job_and_is_labeled(self):
        jobs = [{"required_skills": ["Python", "Python", "SQL"]},
                {"required_skills": ["Python"]}]
        report = JobIntelligenceAgent.sample(jobs, 8)
        self.assertEqual(report.skills[0].job_count, 2)
        self.assertTrue(report.truncated)

    def test_recommendations_do_not_count_related_as_proficiency(self):
        resume = ObjectId()
        job = {"_id": ObjectId(), "title": "Backend Engineer",
               "company_name": "Example Co",
               "required_skills": ["Python", "Django", "Rust"]}
        result = JobIntelligenceAgent.suggestions(resume, ["Python"], [job], 1, 10)
        self.assertEqual(result.suggestions[0].documented_coverage, round(1 / 3, 4))
        self.assertEqual(result.suggestions[0].related_skills, ["Django"])


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_candidate_owner_checked_before_private_resume_read(self):
        owner, resume = ObjectId(), ObjectId()
        service = JobIntelligenceService.__new__(JobIntelligenceService)
        service.candidates = MagicMock()
        service.candidates._candidate = AsyncMock(return_value=owner)
        service.resumes = MagicMock()
        service.resumes.get = AsyncMock(return_value={
            "processing": {"index_status": "indexed",
                           "profile": {"skills": [{"quote": "Python"}]}}
        })
        service.jobs = MagicMock()
        service.jobs.criteria.return_value = {"status": "published"}
        service.jobs.search = AsyncMock(return_value=([], 0))
        await service.recommend("token", resume, 5)
        service.resumes.get.assert_awaited_once_with(owner, resume)
        service.jobs.search.assert_awaited_once()
