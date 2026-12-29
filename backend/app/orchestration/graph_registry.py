"""Explicit dependency injection; orchestration never constructs business services."""
from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable, Mapping

from app.orchestration.state import AgentName, AgentRequest, AgentResult

AgentHandler = Callable[[AgentRequest], object]


class AgentRegistry:
    def __init__(self, handlers: Mapping[AgentName, AgentHandler], *, tenant_id: str | None = None):
        self.handlers = dict(handlers)
        self.tenant_id = tenant_id
        if any(not isinstance(name, AgentName) for name in self.handlers):
            raise ValueError("Agent registry keys must be AgentName values")

    async def execute(self, request: AgentRequest) -> AgentResult:
        if self.tenant_id is not None and request.tenant_id != self.tenant_id:
            raise PermissionError("Agent request tenant mismatch")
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
        if result.agent != request.agent or result.correlation_id != request.correlation_id:
            raise ValueError("Agent response does not match request contract")
        if result.status != "completed":
            raise RuntimeError(result.error_code or "Agent execution failed")
        return result
