"""Bounded, explicit retries for safe, side-effect-free agent operations."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Awaitable, Callable, TypeVar

from app.orchestration.state import AgentName

T = TypeVar("T")

# Creating assessments, mock sessions or indexing resumes must never be replayed
# automatically after an ambiguous timeout; their side effects may have committed.
RETRYABLE_AGENTS = frozenset({
    AgentName.CANDIDATE_SELECTION,
    AgentName.BIAS_AUDIT,
    AgentName.DEBATE_PANEL,
    AgentName.PREDICTIVE_SUCCESS,
    AgentName.CAREER_COACH,
    AgentName.JOB_INTELLIGENCE,
    AgentName.KNOWLEDGE_ASSISTANT,
    AgentName.RESUME_INTELLIGENCE,
    AgentName.JOB_DESCRIPTION_GENERATOR,
})


@dataclass(frozen=True, slots=True)
class ExecutionPolicy:
    attempts: int = 2
    timeout_seconds: float = 90
    initial_backoff_seconds: float = 0.2

    def __post_init__(self):
        if type(self.attempts) is not int or not (1 <= self.attempts <= 3):
            raise ValueError("attempts must be between 1 and 3")
        if not (0.1 <= self.timeout_seconds <= 180):
            raise ValueError("timeout_seconds must be between 0.1 and 180")
        if not (0 <= self.initial_backoff_seconds <= 5):
            raise ValueError("backoff must be between 0 and 5 seconds")


async def run_with_policy(
    invoke: Callable[[], Awaitable[T]], agent: AgentName, policy: ExecutionPolicy,
) -> tuple[T, int]:
    maximum = policy.attempts if agent in RETRYABLE_AGENTS else 1
    for attempt in range(1, maximum + 1):
        try:
            return await asyncio.wait_for(invoke(), timeout=policy.timeout_seconds), attempt
        except TimeoutError:
            # Cancellation of an await does not prove native work has stopped.
            # Do not retry an ambiguous timeout, even for advisory operations.
            raise
        except ConnectionError:
            if attempt >= maximum:
                raise
            await asyncio.sleep(policy.initial_backoff_seconds * (2 ** (attempt - 1)))
    raise AssertionError("Unreachable retry state")
