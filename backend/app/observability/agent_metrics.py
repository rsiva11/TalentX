"""Thread-safe, bounded per-process metrics for specialist agent calls."""
import asyncio
import inspect
from functools import wraps
from threading import Lock
from time import perf_counter
from datetime import datetime, timezone

AGENTS = ["bias_audit","candidate_selection","career_coach","debate_panel","interview_assistant","job_description_generator","job_intelligence","knowledge_assistant","predictive_success","questionnaire_preparation","resume_intelligence","resume_processing"]
_lock = Lock()
_metrics = {name: {"started": 0, "active": 0, "succeeded": 0, "failed": 0,
                   "cancelled": 0, "duration_seconds": 0.0, "last_finished_at": None}
            for name in AGENTS}

def _begin(name):
    with _lock:
        _metrics[name]["started"] += 1
        _metrics[name]["active"] += 1
    return perf_counter()

def _finish(name, start, outcome):
    with _lock:
        row = _metrics[name]
        row["active"] -= 1
        row[outcome] += 1
        row["duration_seconds"] += max(0.0, perf_counter() - start)
        row["last_finished_at"] = datetime.now(timezone.utc).isoformat()

def monitor_agent(name):
    if name not in _metrics:
        raise ValueError("Unknown specialist agent")
    def decorate(fn):
        if inspect.iscoroutinefunction(fn):
            @wraps(fn)
            async def async_call(*args, **kwargs):
                start = _begin(name)
                outcome = "failed"
                try:
                    result = await fn(*args, **kwargs)
                    outcome = "succeeded"
                    return result
                except asyncio.CancelledError:
                    outcome = "cancelled"
                    raise
                finally:
                    _finish(name, start, outcome)
            return async_call
        @wraps(fn)
        def sync_call(*args, **kwargs):
            start = _begin(name)
            outcome = "failed"
            try:
                result = fn(*args, **kwargs)
                outcome = "succeeded"
                return result
            finally:
                _finish(name, start, outcome)
        return sync_call
    return decorate

def agent_snapshot():
    with _lock:
        return [{"name": name, **row} for name, row in _metrics.items()]
