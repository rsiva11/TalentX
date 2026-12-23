"""Completion-token throughput across measured runs."""


def tokens_per_second(total_tokens: int, total_seconds: float) -> float | None:
    return round(total_tokens / total_seconds, 2) if total_seconds > 0 else None
