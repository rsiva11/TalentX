"""Bounded exponential backoff for transient local inference failures."""
import asyncio


def retry_delay(attempt: int) -> float:
    if attempt < 1:
        raise ValueError("attempt must start at 1")
    return min(0.25 * (2 ** (attempt - 1)), 4.0)


async def backoff(attempt: int) -> None:
    await asyncio.sleep(retry_delay(attempt))
