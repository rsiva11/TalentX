"""Timeout and semaphore controls preserving capacity until CPU work has ended.

asyncio.wait_for cannot kill a CPU/GPU thread. Shielding keeps the model job
inside the concurrency semaphore until it really finishes, even after timeout.
"""
import asyncio
from collections.abc import Callable
from typing import TypeVar

T = TypeVar("T")


class ExecutionPolicy:
    def __init__(self, max_concurrency: int, timeout_seconds: float):
        if max_concurrency <= 0 or timeout_seconds <= 0:
            raise ValueError("Concurrency and timeout must be positive")
        self.semaphore = asyncio.Semaphore(max_concurrency)
        self.timeout_seconds = timeout_seconds

    async def run(self, func: Callable[[], T]) -> T:
        async def bounded():
            async with self.semaphore:
                return await asyncio.to_thread(func)

        worker = asyncio.create_task(bounded())
        # Consume any exception from work which finishes after caller timed out.
        worker.add_done_callback(lambda task: task.exception() if not task.cancelled() else None)
        return await asyncio.wait_for(asyncio.shield(worker), timeout=self.timeout_seconds)
