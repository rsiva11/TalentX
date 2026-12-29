"""Offline execution-path tests: fan-out, join, approval, failure, isolation."""
import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.agents.debate_panel.schemas import PanelEvidence
from app.orchestration.graph_builder import build_agent_graph
from app.orchestration.graph_registry import AgentRegistry
from app.orchestration.state import AgentName, AgentRequest
from app.orchestration.workflows.recruitment_graph import build_recruitment_graph


class DispatchTests(unittest.IsolatedAsyncioTestCase):
    async def test_parallel_agents_keep_independent_outputs(self):
        async def handler(request):
            await asyncio.sleep(0)
            return {
                "agent": request.agent.value, "correlation_id": request.correlation_id,
                "status": "completed", "output": {"ok": True},
            }
        names = [AgentName.RESUME_PROCESSING, AgentName.JOB_INTELLIGENCE,
                 AgentName.CAREER_COACH]
        graph = build_agent_graph(AgentRegistry({name: handler for name in names}))
        requests = [
            AgentRequest(agent=name, correlation_id=str(index), tenant_id="tenant")
            .model_dump(mode="json")
            for index, name in enumerate(names)
        ]
        result = await graph.ainvoke({"requests": requests})
        self.assertEqual({r["agent"] for r in result["results"]}, {n.value for n in names})
        self.assertEqual(len(result["events"]), 3)

    async def test_missing_handler_fails_closed(self):
        graph = build_agent_graph(AgentRegistry({}))
        request = AgentRequest(
            agent=AgentName.BIAS_AUDIT, correlation_id="r1", tenant_id="tenant",
        )
        output = await graph.ainvoke({"requests": [request.model_dump(mode="json")]})
        self.assertEqual(output["results"][0]["status"], "failed")
        self.assertEqual(output["results"][0]["error_code"], "AGENT_EXECUTION_FAILED")

    async def test_cross_tenant_dispatch_rejected(self):
        graph = build_agent_graph(AgentRegistry({}))
        requests = [
            AgentRequest(agent=AgentName.BIAS_AUDIT, correlation_id="one", tenant_id="a"),
            AgentRequest(agent=AgentName.CAREER_COACH, correlation_id="two", tenant_id="b"),
        ]
        with self.assertRaises(ValueError):
            await graph.ainvoke({"requests": [r.model_dump(mode="json") for r in requests]})


class RecruitmentGraphTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.graph = build_recruitment_graph(checkpointer=InMemorySaver())
        self.evidence = PanelEvidence(
            application_id="application", job_id="job",
            required_skills=["Python"], assessment_scores=[("assessment", 8, 10)],
        ).model_dump(mode="json")

    async def test_parallel_panel_pauses_and_resumes(self):
        config = {"configurable": {"thread_id": "phase9-reviewed"}}
        paused = await self.graph.ainvoke({"evidence": self.evidence}, config)
        self.assertEqual((await self.graph.aget_state(config)).next, ("human_review",))
        self.assertTrue(paused["report"]["advisory_only"])
        self.assertTrue(paused["report"]["review_required"])
        self.assertEqual(paused["technical"]["evaluator"], "technical")
        self.assertEqual(paused["collaboration"]["evaluator"], "collaboration")
        self.assertEqual(paused["skeptical"]["evaluator"], "skeptical")
        resumed = await self.graph.ainvoke(Command(resume={
            "approved": True, "reviewer_id": "recruiter", "note": "Reviewed",
        }), config)
        self.assertEqual(resumed["status"], "acknowledged")
        self.assertEqual((await self.graph.aget_state(config)).next, ())
        self.assertNotIn("hiring_decision", resumed)

    async def test_negative_review_never_rejects_candidate(self):
        config = {"configurable": {"thread_id": "phase9-declined"}}
        await self.graph.ainvoke({"evidence": self.evidence}, config)
        outcome = await self.graph.ainvoke(Command(resume={
            "approved": False, "reviewer_id": "recruiter",
        }), config)
        self.assertEqual(outcome["status"], "review_declined")
        self.assertTrue(outcome["report"]["advisory_only"])

    def test_checkpoint_is_required(self):
        with self.assertRaises(ValueError):
            build_recruitment_graph(checkpointer=None)


class WorkflowServiceTests(unittest.IsolatedAsyncioTestCase):
    async def test_recruiter_authorization_precedes_evidence_read(self):
        from app.core.exceptions import ForbiddenException
        from app.services.workflow_service import WorkflowService

        service = WorkflowService.__new__(WorkflowService)
        service.db = MagicMock()
        service.evidence = MagicMock()
        service.evidence.collect = AsyncMock()
        with patch("app.services.workflow_service.resolve_tenant_context", new_callable=AsyncMock) as ctx:
            ctx.return_value = SimpleNamespace(role="organization_admin", user_id="u")
            with self.assertRaises(ForbiddenException):
                await service.start("token", "tenant", "application")
        service.evidence.collect.assert_not_awaited()

    async def test_review_identity_is_server_derived(self):
        from app.services.workflow_service import WorkflowService

        service = WorkflowService.__new__(WorkflowService)
        service._authorize = AsyncMock(return_value=SimpleNamespace(user_id="trusted-recruiter"))
        service.executions = MagicMock()
        service.executions.transition = AsyncMock(return_value={"status": "resuming"})
        service.executions.finish = AsyncMock()
        graph = MagicMock()
        graph.aget_state = AsyncMock(return_value=SimpleNamespace(next=("human_review",)))
        graph.ainvoke = AsyncMock(return_value={"status": "acknowledged", "report": {}})
        service._graph = MagicMock(return_value=graph)
        outcome = await service.review(
            "token", "tenant", "thread",
            SimpleNamespace(approved=True, note="Reviewed"),
        )
        self.assertEqual(outcome["status"], "acknowledged")
        resume = graph.ainvoke.await_args.args[0]
        self.assertEqual(resume.resume["reviewer_id"], "trusted-recruiter")
        service._graph.assert_called_once_with("tenant", "thread")
