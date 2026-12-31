"""A bounded deterministic graph, invoked only by the approved outbox worker.

No model sees email content or the one-use lease. MongoDB is the durable state;
the side-effecting node deliberately has no graph retry or checkpoint replay.
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.mcp.client import call_email_tool
from app.guardrails.tools.tool_permission_guard import ToolOrigin


async def _worker_call(name, arguments):
    return await call_email_tool(name, arguments, origin=ToolOrigin.OUTBOX_WORKER)


class DeliveryState(TypedDict, total=False):
    outcome: str


TOOLS_BY_KIND = {
    "assessment_invitation": "submit_assessment_invitation",
    "application_status": "submit_application_status",
    "offer_letter": "submit_approved_offer_letter",
    "interview_reminder": "submit_interview_reminder",
}


def build_delivery_graph(tenant_id: str, email_id: str, lease: str, *, kind: str, caller=_worker_call):
    tool = TOOLS_BY_KIND[kind]
    async def submit(state):
        outcome = await caller(tool,
                               {"tenant_id": tenant_id, "email_id": email_id, "lease": lease})
        return {"outcome": outcome}

    graph = StateGraph(DeliveryState)
    graph.add_node("submit_approved", submit)
    graph.add_edge(START, "submit_approved")
    graph.add_edge("submit_approved", END)
    return graph.compile()
