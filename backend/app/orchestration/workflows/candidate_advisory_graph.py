"""Candidate-owned LangGraph: parallel match/career, match-gated bias audit.

Authorization is performed by each injected domain operation; these values
never become visible to recruiters or the platform admin.
"""
from __future__ import annotations

import asyncio
from typing import Awaitable, Callable, TypedDict

from langgraph.graph import END, START, StateGraph

from app.guardrails.agents.agent_budget_guard import MAX_RESULT_BYTES, validate_state
from app.guardrails.agents.agent_memory_guard import reject_credential_fields
from app.schemas.candidate_advisory_schema import CandidateAdvisoryReport

AsyncAdvisoryOperation = Callable[[], Awaitable[object]]


class CandidateAdvisoryState(TypedDict, total=False):
    match: dict
    career_plan: dict
    bias_audit: dict


def _as_dict(result: object) -> dict:
    # Phase 7 agents return validated Pydantic response models.
    data = result.model_dump(mode="json")
    validate_state(data, max_bytes=MAX_RESULT_BYTES)
    reject_credential_fields(data)
    return data


def build_candidate_advisory_graph(
    *, match: AsyncAdvisoryOperation, career: AsyncAdvisoryOperation,
    audit: AsyncAdvisoryOperation,
):
    builder = StateGraph(CandidateAdvisoryState)

    async def matching_node(state: CandidateAdvisoryState):
        return {"match": _as_dict(await match())}

    async def career_node(state: CandidateAdvisoryState):
        return {"career_plan": _as_dict(await career())}

    async def audit_node(state: CandidateAdvisoryState):
        if "match" not in state:
            raise RuntimeError("Bias audit cannot run before successful matching")
        return {"bias_audit": _as_dict(await audit())}

    builder.add_node("candidate_selection", matching_node)
    builder.add_node("career_coach", career_node)
    builder.add_node("bias_audit", audit_node)
    builder.add_edge(START, "candidate_selection")
    builder.add_edge(START, "career_coach")
    builder.add_edge("candidate_selection", "bias_audit")
    builder.add_edge("career_coach", END)
    builder.add_edge("bias_audit", END)
    return builder.compile()


async def run_candidate_advisory(*, match, career, audit) -> CandidateAdvisoryReport:
    graph = build_candidate_advisory_graph(match=match, career=career, audit=audit)
    state = await asyncio.wait_for(graph.ainvoke({}, {"recursion_limit": 10}), timeout=120)
    return CandidateAdvisoryReport.model_validate(state)
