"""Phase 9 operational tests for retry policies, contracts and cancellation races."""
import asyncio
import ast
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from app.orchestration.execution_policy import ExecutionPolicy, run_with_policy
from app.orchestration.graph_registry import AgentRegistry
from app.orchestration.state import AgentName, AgentRequest
from app.orchestration.workflows.recruitment_graph import build_recruitment_graph
from langgraph.checkpoint.memory import InMemorySaver


class AgentHandlerStructureTests(unittest.TestCase):
    def test_all_twelve_agents_have_production_handler_bindings(self):
        path = Path(__file__).resolve().parents[1] / "app/orchestration/agent_handlers.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {
            key.attr for item in ast.walk(tree)
            if isinstance(item, ast.Dict)
            for key in item.keys
            if isinstance(key, ast.Attribute) and isinstance(key.value, ast.Name)
            and key.value.id == "AgentName"
        }
        self.assertEqual(names, set(AgentName.__members__))

    def test_no_token_serialization_in_agent_payload(self):
        path = Path(__file__).resolve().parents[1] / "app/orchestration/agent_handlers.py"
        source = path.read_text(encoding="utf-8")
        self.assertNotIn('"access_token": access_token', source)


class RetryTests(unittest.IsolatedAsyncioTestCase):
    async def test_safe_agent_retries_transient_failure(self):
        calls = 0

        async def flaky():
            nonlocal calls
            calls += 1
            if calls == 1:
                raise ConnectionError("temporary")
            return "ok"

        result, attempts = await run_with_policy(
            flaky, AgentName.JOB_INTELLIGENCE,
            ExecutionPolicy(attempts=2, initial_backoff_seconds=0),
        )
        self.assertEqual((result, attempts), ("ok", 2))

    async def test_side_effecting_agent_never_auto_replayed(self):
        calls = 0

        async def flaky():
            nonlocal calls
            calls += 1
            raise TimeoutError()

        with self.assertRaises(TimeoutError):
            await run_with_policy(
                flaky, AgentName.QUESTIONNAIRE_PREPARATION,
                ExecutionPolicy(attempts=3, initial_backoff_seconds=0),
            )
        self.assertEqual(calls, 1)

    async def test_retry_budget_is_bounded(self):
        calls = 0

        async def fail():
            nonlocal calls
            calls += 1
            raise ConnectionError()

        with self.assertRaises(ConnectionError):
            await run_with_policy(
                fail, AgentName.BIAS_AUDIT,
                ExecutionPolicy(attempts=3, initial_backoff_seconds=0),
            )
        self.assertEqual(calls, 3)

    async def test_tenant_bound_registry_rejects_before_handler(self):
        handler = AsyncMock()
        registry = AgentRegistry({AgentName.CAREER_COACH: handler}, tenant_id="tenant-a")
        with self.assertRaises(PermissionError):
            await registry.execute(AgentRequest(
                tenant_id="tenant-b", agent=AgentName.CAREER_COACH,
                correlation_id="one",
            ))
        handler.assert_not_awaited()


class RecruitmentMetadataTests(unittest.IsolatedAsyncioTestCase):
    async def test_node_events_are_metadata_only(self):
        graph = build_recruitment_graph(checkpointer=InMemorySaver())
        out = await graph.ainvoke(
            {"evidence": {"application_id": "a", "job_id": "b"}},
            {"configurable": {"thread_id": "metadata"}},
        )
        events = out["events"]
        self.assertEqual(len(events), 4)
        self.assertEqual({e["agent"] for e in events}, {
            "technical_evaluator", "collaboration_evaluator",
            "skeptical_auditor", "moderator",
        })
        for event in events:
            self.assertNotIn("evidence", event)
            self.assertNotIn("report", event)
            self.assertGreaterEqual(event["duration_ms"], 0)


class CancellationTests(unittest.IsolatedAsyncioTestCase):
    async def test_running_cancellation_sets_requested_state(self):
        from app.services.workflow_service import WorkflowService

        service = WorkflowService.__new__(WorkflowService)
        service._authorize = AsyncMock(return_value=SimpleNamespace(user_id="recruiter"))
        service.executions = MagicMock()
        service.executions.transition = AsyncMock(side_effect=[None, {"status": "cancel_requested"}])
        result = await service.cancel("token", "tenant", "thread")
        self.assertEqual(result["status"], "cancel_requested")
        self.assertEqual(service.executions.transition.await_count, 2)
