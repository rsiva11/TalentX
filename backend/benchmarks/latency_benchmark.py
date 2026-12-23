"""Latency statistics for real local model inference."""
from statistics import median


def latency_summary(values: list[float]) -> dict:
    if not values:
        return {"p50_ms": None, "p95_ms": None, "min_ms": None, "max_ms": None}
    ordered = sorted(values)
    p95_idx = max(0, (95 * len(ordered) + 99) // 100 - 1)
    return {
        "p50_ms": round(median(values) * 1000, 2),
        "p95_ms": round(ordered[p95_idx] * 1000, 2),
        "min_ms": round(ordered[0] * 1000, 2),
        "max_ms": round(ordered[-1] * 1000, 2),
    }
