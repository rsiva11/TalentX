"""Focused offline tests for chatbot intents, ATS integration and owner security."""
import unittest
from unittest.mock import AsyncMock, MagicMock
from bson import ObjectId
from app.agents.resume_intelligence.agent import ResumeIntelligenceAgent
from app.engines.ats_scoring_engine import analyze
from app.agents.resume_intelligence.schemas import ResumeChatRequest
from app.services.resume_intelligence_service import ResumeIntelligenceService


class ResumeIntelligenceTests(unittest.TestCase):
    def setUp(self):
        self.resume_id = str(ObjectId())
        self.ats = analyze(
            "Experience:\nBuilt Python APIs.\nSkills:\nPython\nEducation:\nBSc",
            self.resume_id,
        )

    def test_ats_score_matches_existing_engine(self):
        result = ResumeIntelligenceAgent.reply(
            "What is my ATS score?", resume_id=self.resume_id,
            job_id=None, ats=self.ats,
        )
        self.assertEqual(result.topic, "ats")
        self.assertEqual(result.ats_report.score, self.ats.score)
        self.assertIn("heuristic", result.answer)
        self.assertTrue(result.advisory_only)

    def test_builder_guidance_does_not_fabricate_metrics(self):
        result = ResumeIntelligenceAgent.reply(
            "How can I build an ATS-friendly resume?", resume_id=self.resume_id,
            job_id=None, ats=self.ats,
        )
        self.assertEqual(result.topic, "resume_building")
        self.assertTrue(any("truthful" in tip.lower() for tip in result.suggestions))

    def test_upskill_without_job_is_actionable(self):
        result = ResumeIntelligenceAgent.reply(
            "How should I upskill?", resume_id=self.resume_id,
            job_id=None, ats=self.ats,
        )
        self.assertEqual(result.topic, "upskilling")
        self.assertTrue(result.suggestions)


class ResumeIntelligenceServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_resume_owner_scope_precedes_job_lookup(self):
        owner, resume_id = ObjectId(), ObjectId()
        service = ResumeIntelligenceService.__new__(ResumeIntelligenceService)
        service.auth = MagicMock()
        service.auth._candidate = AsyncMock(return_value=owner)
        service.resumes = MagicMock()
        service.resumes.get = AsyncMock(return_value=None)
        service.jobs = MagicMock()
        service.jobs.get_published = AsyncMock()
        from app.core.exceptions import NotFoundException
        with self.assertRaises(NotFoundException):
            await service.chat("token", resume_id, ResumeChatRequest(
                question="What is my ATS score?", job_id=str(ObjectId()),
            ))
        service.resumes.get.assert_awaited_once_with(owner, resume_id)
        service.jobs.get_published.assert_not_awaited()
