"""Explicit allowlists and non-decisional workflow policy."""
from app.orchestration.state import AgentName

AGENT_NAMES = frozenset(agent.value for agent in AgentName)
RECRUITMENT_EVALUATORS = frozenset({
    AgentName.CANDIDATE_SELECTION, AgentName.BIAS_AUDIT, AgentName.DEBATE_PANEL,
})

def validate_routing(agents: list[AgentName], *, maximum: int = 12) -> None:
    if not agents or len(agents) > maximum or len(set(agents)) != len(agents):
        raise ValueError("Workflow must contain unique agents within the execution limit")
    if any(agent not in AgentName for agent in agents):
        raise ValueError("Unknown agent")
