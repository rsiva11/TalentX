"""Focused offline tests: unsupported evidence, sensitivity and ownership."""
import unittest
from unittest.mock import AsyncMock

from bson import ObjectId

from app.agents.bias_audit import BiasAuditAgent
from app.engines.matching_engine import score_match
from app.guardrails.recruitment.fairness_guard import audit_match_evidence


class BiasAuditTests(unittest.TestCase):
    def test_verified_skill_has_no_delta(self):
        baseline = score_match("job", "resume", ["Python"], ["Python"], 0.8)
        report = audit_match_evidence(baseline, ["Python"], ["Python"], "Python developer")
        self.assertEqual(report.score_delta, 0)
        self.assertFalse(report.review_required)
        self.assertEqual(report.assessment, "limited_checks_passed")

    def test_unsupported_skill_escalates(self):
        baseline = score_match("job", "resume", ["Python"], ["Python"], 0.8)
        report = audit_match_evidence(baseline, ["Python"], ["Python"], "Java developer")
        self.assertTrue(report.review_required)
        self.assertGreater(report.score_delta, 0.05)
        self.assertIn("ungrounded_skills", [item.code for item in report.findings])
        self.assertIn("semantic_index_unverified", [item.code for item in report.findings])

    def test_missing_job_criteria_requires_review(self):
        baseline = score_match("job", "resume", [], ["Python"], 0.8)
        report = audit_match_evidence(baseline, [], ["Python"], "Python developer")
        self.assertTrue(report.review_required)


class BiasAuditWiringTests(unittest.IsolatedAsyncioTestCase):
    async def test_private_candidate_scope_is_preserved(self):
        owner, resume, job = ObjectId(), ObjectId(), ObjectId()
        selector, resumes, jobs = AsyncMock(), AsyncMock(), AsyncMock()
        selector.preview.return_value = score_match(
            str(job), str(resume), ["Python"], ["Python"], 0.8
        )
        resumes.get.return_value = {
            "extracted_text": "Python developer",
            "processing": {"profile": {"skills": [{"quote": "Python"}]}}
        }
        jobs.get_published.return_value = {"required_skills": ["Python"]}
        result = await BiasAuditAgent(selector, resumes, jobs).run(owner, resume, job)
        self.assertFalse(result.review_required)
        selector.preview.assert_awaited_once_with(owner, resume, job)
        resumes.get.assert_awaited_once_with(owner, resume)
