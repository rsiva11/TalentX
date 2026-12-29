"""End-to-end candidate advisory graph and safe workflow lifecycle tests."""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from app.agents.bias_audit.schemas import BiasAuditReport
from app.agents.candidate_selection.schemas import MatchPreview
from app.agents.career_coach.schemas import CareerPlan
from app.core.exceptions import ForbiddenException
from app.orchestration.workflows.candidate_advisory_graph import run_candidate_advisory
from app.services.candidate_selection_service import CandidateSelectionService


def advisory_fixtures():
    match = MatchPreview(
        job_id="job", resume_id="resume", semantic_score=0,
        graph_score=0, combined_score=0, matches=[], missing_skills=["Python"],
    )
    career = CareerPlan(
        job_id="job", resume_id="resume", job_title="Developer", coverage=0,
    )
    audit = BiasAuditReport(
        job_id="job", resume_id="resume", baseline=match,
        evidence_only_score=0, score_delta=0, review_required=True,
        findings=[], assessment="requires_human_review",
    )
    return match, career, audit


class CandidateAdvisoryTests(unittest.IsolatedAsyncioTestCase):
    async def test_parallel_career_and_match_then_bias_audit(self):
        match_result, career_result, audit_result = advisory_fixtures()
        progress = []
        started = asyncio.Event()
        career_started = asyncio.Event()

        async def match():
            progress.append("match_started")
            started.set()
            await asyncio.wait_for(career_started.wait(), 2)
            progress.append("match_completed")
            return match_result

        async def career():
            progress.append("career_started")
            career_started.set()
            await asyncio.wait_for(started.wait(), 2)
            return career_result

        async def audit():
            self.assertIn("match_completed", progress)
            progress.append("audit")
            return audit_result

        report = await run_candidate_advisory(match=match, career=career, audit=audit)
        self.assertTrue(report.advisory_only)
        self.assertTrue(report.match.advisory_only)
        self.assertTrue(report.career_plan.advisory_only)
        self.assertEqual(report.bias_audit.assessment, "requires_human_review")
        self.assertEqual(progress.count("audit"), 1)

    async def test_audit_is_not_called_when_matching_fails(self):
        _, career_result, _ = advisory_fixtures()
        audit = AsyncMock()

        async def failing_match():
            raise ValueError("resume not indexed")

        with self.assertRaises(ValueError):
            await run_candidate_advisory(
                match=failing_match,
                career=lambda: asyncio.sleep(0, result=career_result),
                audit=audit,
            )
        audit.assert_not_awaited()

    async def test_candidate_authentication_precedes_graph(self):
        service = CandidateSelectionService.__new__(CandidateSelectionService)
        service.resumes = MagicMock()
        service.resumes._candidate = AsyncMock(side_effect=ForbiddenException())
        with patch(
            "app.services.candidate_selection_service.run_candidate_advisory",
            new_callable=AsyncMock,
        ) as graph:
            with self.assertRaises(ForbiddenException):
                await service.advisory("bad-token", "resume", "job")
            graph.assert_not_awaited()


class WorkflowCommitTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancelled_start_does_not_publish_panel_report(self):
        from app.services.workflow_service import WorkflowService

        service = WorkflowService.__new__(WorkflowService)
        service._authorize = AsyncMock(
            return_value=SimpleNamespace(user_id="recruiter")
        )
        service.evidence = MagicMock()
        service.evidence.collect = AsyncMock(return_value={
            "application_id": "application", "job_id": "job",
        })
        service.executions = MagicMock()
        service.executions.create = AsyncMock()
        # Running -> pending_review fails because cancellation was requested.
        # cancel_requested -> cancelled succeeds.
        service.executions.transition = AsyncMock(side_effect=[
            None, {"status": "cancelled"},
        ])
        graph = MagicMock()
        graph.ainvoke = AsyncMock(return_value={"report": {"advisory_only": True}})
        graph.aget_state = AsyncMock(
            return_value=SimpleNamespace(next=("human_review",))
        )
        service._graph = MagicMock(return_value=graph)

        result = await service.start("token", "tenant", "application")
        self.assertEqual(result["status"], "cancelled")
        self.assertNotIn("report", result)
        self.assertEqual(
            service.executions.transition.await_args_list[1].args[2:],
            ("cancel_requested", "cancelled"),
        )
