"""A bounded deterministic graph, invoked only by the approved outbox worker.

No model sees email content or the one-use lease. MongoDB is the durable state;
the side-effecting node deliberately has no graph retry or checkpoint replay.
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.mcp.client import call_email_tool


class DeliveryState(TypedDict, total=False):
    outcome: str


def build_delivery_graph(tenant_id: str, email_id: str, lease: str, caller=call_email_tool):
    async def submit(state):
        outcome = await caller("submit_approved_recruitment_email",
                               {"tenant_id": tenant_id, "email_id": email_id, "lease": lease})
        return {"outcome": outcome}

    graph = StateGraph(DeliveryState)
    graph.add_node("submit_approved", submit)
    graph.add_edge(START, "submit_approved")
    graph.add_edge("submit_approved", END)
    return graph.compile()
