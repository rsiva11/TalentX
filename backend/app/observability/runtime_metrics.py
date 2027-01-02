"""Bounded, process-local telemetry; no prompts, arguments or personal data."""
from collections import Counter, deque
from datetime import datetime, timezone
from threading import Lock

_lock = Lock()
_started = datetime.now(timezone.utc).isoformat()
_counts = Counter()
_events = deque(maxlen=100)
_inference = Counter()

def record_guardrail(event):
    with _lock:
        _counts["guardrail:" + event] += 1
        _events.append({"event": event, "timestamp": datetime.now(timezone.utc).isoformat()})

def record_inference(result=None, *, outcome="success"):
    with _lock:
        _counts["inference:" + outcome] += 1
        if result is not None:
            _inference["prompt_tokens"] += result.prompt_tokens
            _inference["completion_tokens"] += result.completion_tokens
            _inference["latency_seconds"] += result.latency_seconds
            _inference["attempts"] += result.attempts
            _inference["fallbacks"] += int(result.used_fallback)
            _counts["model:" + result.model_key] += 1

def record_mcp(outcome):
    with _lock:
        _counts["mcp:" + outcome] += 1

def snapshot():
    with _lock:
        return {"scope": "current_api_process", "started_at": _started,
                "counts": dict(_counts), "inference": dict(_inference),
                "recent_guardrails": list(reversed(_events))}
