"""Cancellation supervision for asynchronous LangGraph executions.

Polls durable tenant-scoped status while a graph is active. This cancels an
awaiting asyncio task, not external inference processes or synchronous code.
The Mongo compare-and-swap transition is still authoritative.
"""
from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")


class WorkflowCancellationRequested(Exception):
    """Another worker marked this execution for cancellation."""


async def run_cancellable(
    operation: Awaitable[T],
    *,
    should_cancel: Callable[[], Awaitable[bool]],
    timeout_seconds: float = 120.0,
    poll_interval_seconds: float = 0.25,
) -> T:
    """Monitor persisted cancellation without exposing private graph state.

    On cancellation, request asyncio task cancellation; do not replay or
    automatically retry potentially side-effecting agent operations.
    """
    if not 0 < poll_interval_seconds <= 5:
        raise ValueError("poll_interval_seconds must be in (0, 5]")
    if not 0 < timeout_seconds <= 300:
        raise ValueError("timeout_seconds must be in (0, 300]")
    task = asyncio.ensure_future(operation)
    started = time.monotonic()
    try:
        while True:
            remaining = timeout_seconds - (time.monotonic() - started)
            if remaining <= 0:
                raise TimeoutError("Workflow exceeded execution deadline")
            done, _ = await asyncio.wait(
                {task}, timeout=min(poll_interval_seconds, remaining),
                return_when=asyncio.FIRST_COMPLETED,
            )
            if done:
                # Preserve the original graph failure and its checkpoint.
                return task.result()
            if await should_cancel():
                raise WorkflowCancellationRequested("Workflow cancellation requested")
    finally:
        if not task.done():
            task.cancel()
            # Never hang the service if a dependency suppresses cancellation.
            await asyncio.wait({task}, timeout=0.1)
            if not task.done():
                task.add_done_callback(_consume_result)


def _consume_result(task: asyncio.Future) -> None:
    if not task.cancelled():
        try:
            task.exception()
        except Exception:
            pass
