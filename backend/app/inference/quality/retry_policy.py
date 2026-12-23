"""Bounded exponential backoff for transient local inference failures."""
import asyncio


def retry_delay(attempt: int) -> float:
    if attempt < 1:
        raise ValueError("attempt must start at 1")
    return min(0.25 * (2 ** (attempt - 1)), 4.0)


async def backoff(attempt: int) -> None:
    await asyncio.sleep(retry_delay(attempt))

def is_memory_exhaustion(error: BaseException) -> bool:
    """OOM is not a transient provider error: do not retry or load fallback."""
    if isinstance(error, MemoryError):
        return True
    message = str(error).casefold()
    return any(fragment in message for fragment in (
        "out of memory",
        "outofmemoryerror",
        "defaultcpuallocator",
        "cannot allocate memory",
        "can't allocate memory",
        "not enough memory",
    ))
