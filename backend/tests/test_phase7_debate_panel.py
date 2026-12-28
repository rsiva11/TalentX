"""Focused offline tests for evidence-only panel and recruiter access."""
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
from bson import ObjectId
from app.agents.debate_panel.agent import evaluate_panel
from app.agents.debate_panel.schemas import PanelEvidence
from app.core.exceptions import ForbiddenException
from app.services.evaluation_service import EvaluationService


class PanelTests(unittest.TestCase):
    def test_technical_evidence_never_becomes_hiring_verdict(self):
        data = PanelEvidence(
            application_id=str(ObjectId()), job_id=str(ObjectId()),
            required_skills=["Python"],
            assessment_scores=[(str(ObjectId()), 8, 10)],
        )
        report = evaluate_panel(data)
        self.assertTrue(report.advisory_only)
        self.assertTrue(report.review_required)
        self.assertEqual(report.technical.status, "evidence_available")
        self.assertEqual(report.collaboration.status, "insufficient_evidence")
        self.assertTrue(report.unresolved_questions)

    def test_no_evidence_flags_both_areas(self):
        report = evaluate_panel(PanelEvidence(
            application_id=str(ObjectId()), job_id=str(ObjectId()),
        ))
        self.assertEqual(report.technical.status, "insufficient_evidence")
        self.assertEqual(report.collaboration.status, "insufficient_evidence")


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_non_recruiter_is_denied_before_evidence_read(self):
        from app.security.rbac import OrganizationRole
        service = EvaluationService.__new__(EvaluationService)
        service.db = MagicMock()
        service.repo = MagicMock()
        service.repo.collect = AsyncMock()
        with patch("app.services.evaluation_service.resolve_tenant_context",
                   new_callable=AsyncMock) as resolve:
            resolve.return_value = MagicMock(role=OrganizationRole.ORGANIZATION_ADMIN)
            with self.assertRaises(ForbiddenException):
                await service.panel("token", ObjectId(), ObjectId())
        service.repo.collect.assert_not_awaited()
