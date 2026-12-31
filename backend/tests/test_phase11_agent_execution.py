"""Focused offline agent execution boundary regressions."""
import unittest
from unittest.mock import AsyncMock

from app.guardrails.agents.agent_budget_guard import AgentGuardrailViolation
from app.orchestration.execution_policy import ExecutionPolicy, run_with_policy
from app.orchestration.graph_registry import AgentRegistry
from app.orchestration.graph_builder import build_agent_graph
from app.orchestration.state import AgentName, AgentRequest


def request(payload=None):
    return AgentRequest(agent=AgentName.CAREER_COACH, correlation_id="r1",
                        tenant_id="tenant", payload=payload or {})


class AgentExecutionTests(unittest.IsolatedAsyncioTestCase):
    async def test_invalid_state_never_calls_handler(self):
        handler = AsyncMock()
        registry = AgentRegistry({AgentName.CAREER_COACH: handler}, tenant_id="tenant")
        for payload in ({"nested": {"access_token": "secret"}}, {"text": "a" * 65537},
                        {"number": float("nan")}):
            with self.assertRaises(AgentGuardrailViolation):
                await registry.execute(request(payload))
        handler.assert_not_awaited()

    async def test_invalid_handoff_is_not_published(self):
        for output, correlation in (({"password": "secret"}, "r1"), ({}, "wrong")):
            async def handler(req):
                return {"agent": req.agent, "correlation_id": correlation,
                        "status": "completed", "output": output}
            registry = AgentRegistry({AgentName.CAREER_COACH: handler})
            with self.assertRaises(AgentGuardrailViolation):
                await registry.execute(request())

    async def test_timeout_not_retried(self):
        invoke = AsyncMock(side_effect=TimeoutError)
        with self.assertRaises(TimeoutError):
            await run_with_policy(invoke, AgentName.CAREER_COACH,
                                  ExecutionPolicy(attempts=3))
        invoke.assert_awaited_once()

    async def test_fanout_rejected_before_dispatch(self):
        handler = AsyncMock()
        graph = build_agent_graph(AgentRegistry({AgentName.CAREER_COACH: handler}))
        with self.assertRaises(ValueError):
            await graph.ainvoke({"requests": [request().model_dump(mode="json")] * 13})
        handler.assert_not_awaited()
