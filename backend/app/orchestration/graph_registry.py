"""Explicit dependency injection; orchestration never constructs business services."""
from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable, Mapping

from app.guardrails.agents.agent_handoff_guard import validate_payload, validate_handoff
from app.guardrails.agents.agent_permission_guard import require_registry_scope
from app.orchestration.state import AgentName, AgentRequest, AgentResult

AgentHandler = Callable[[AgentRequest], object]


class AgentRegistry:
    def __init__(self, handlers: Mapping[AgentName, AgentHandler], *, tenant_id: str | None = None):
        self.handlers = dict(handlers)
        self.tenant_id = tenant_id
        if any(not isinstance(name, AgentName) for name in self.handlers):
            raise ValueError("Agent registry keys must be AgentName values")

    async def execute(self, request: AgentRequest) -> AgentResult:
        require_registry_scope(request.tenant_id, self.tenant_id)
        validate_payload(request.payload)
        agent, correlation_id = request.agent, request.correlation_id
        request = request.model_copy(deep=True)
        handler = self.handlers.get(request.agent)
        if handler is None:
            raise RuntimeError(f"Agent {request.agent.value} has not been configured")
        if inspect.iscoroutinefunction(handler):
            value = await handler(request)
        else:
            value = await asyncio.to_thread(handler, request)
            if inspect.isawaitable(value):
                value = await value
        result = AgentResult.model_validate(value)
        validate_handoff(agent, correlation_id, result)
        return result
