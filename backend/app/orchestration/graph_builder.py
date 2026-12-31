"""Parallel, bounded LangGraph fan-out for all twelve registered agents.

Handlers must be bound at the application/service composition root. This graph
does not grant access to records or bypass agent-level authorization.
"""
from __future__ import annotations

import asyncio
import operator
import time
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from app.guardrails.agents.agent_budget_guard import validate_state, MAX_PAYLOAD_BYTES
from app.guardrails.agents.agent_handoff_guard import validate_payload
from app.guardrails.agents.agent_loop_guard import validate_fanout
from app.orchestration.execution_policy import ExecutionPolicy, run_with_policy
from app.orchestration.graph_registry import AgentRegistry
from app.orchestration.routing import validate_routing
from app.orchestration.state import AgentName, AgentRequest, AgentResult, ExecutionEvent


class DispatchState(TypedDict, total=False):
    requests: list[dict]
    request: dict
    results: Annotated[list[dict], operator.add]
    events: Annotated[list[dict], operator.add]


def build_agent_graph(registry: AgentRegistry, *, maximum_parallel: int = 4, checkpointer=None, policy: ExecutionPolicy | None = None):
    if type(maximum_parallel) is not int or not 1 <= maximum_parallel <= 12:
        raise ValueError("maximum_parallel must be between 1 and 12")
    semaphore = asyncio.Semaphore(maximum_parallel)
    policy = policy or ExecutionPolicy()
    builder = StateGraph(DispatchState)

    async def run_agent(state: DispatchState):
        request = AgentRequest.model_validate(state["request"])
        start = time.monotonic()
        async with semaphore:
            attempts = 0

            async def invoke_once():
                nonlocal attempts
                attempts += 1
                return await registry.execute(request)

            try:
                result, _ = await run_with_policy(
                    invoke_once, request.agent, policy,
                )
            except asyncio.CancelledError:
                raise
            except Exception:
                # Do not leak model input, private evidence, or exception messages.
                result = AgentResult(
                    agent=request.agent, correlation_id=request.correlation_id,
                    status="failed", error_code="AGENT_EXECUTION_FAILED",
                )
                attempts = max(1, attempts)
            event = ExecutionEvent(
                agent=request.agent.value, status=result.status,
                duration_ms=int((time.monotonic() - start) * 1000),
                attempts=attempts, error_code=result.error_code,
            )
            return {
                "results": [result.model_dump(mode="json")],
                "events": [event.model_dump(mode="json")],
            }

    for agent in AgentName:
        builder.add_node(agent.value, run_agent)
        builder.add_edge(agent.value, END)

    def route(state: DispatchState):
        validate_fanout(state["requests"])
        for raw in state["requests"]:
            validate_state(raw, max_bytes=MAX_PAYLOAD_BYTES + 2048)
        requests = [AgentRequest.model_validate(r) for r in state["requests"]]
        for request in requests:
            validate_payload(request.payload)
        validate_routing([r.agent for r in requests])
        keys = {(r.correlation_id, r.agent) for r in requests}
        if len(keys) != len(requests):
            raise ValueError("Duplicate agent requests")
        tenants = {r.tenant_id for r in requests}
        if len(tenants) != 1:
            raise ValueError("Cross-tenant workflow is not allowed")
        return [Send(r.agent.value, {"request": r.model_dump(mode="json")}) for r in requests]

    builder.add_conditional_edges(START, route)
    return builder.compile(checkpointer=checkpointer)
