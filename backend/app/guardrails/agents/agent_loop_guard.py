"""Bound fan-out prior to request parsing or scheduling."""
from app.guardrails.agents.agent_budget_guard import AgentGuardrailViolation

MAX_AGENT_REQUESTS = 12


def validate_fanout(requests):
    if not isinstance(requests, list) or not 1 <= len(requests) <= MAX_AGENT_REQUESTS:
        raise AgentGuardrailViolation("AGENT_FANOUT_LIMIT")
