"""TalentX 12-layer architecture map and declared integration boundaries. 

This registry describes module ownership, not readiness of unfinished modules.
Inference engineering (latency, quality, throughput, cost, fallbacks) is a
cross-cutting capability, not an additional numbered architectural layer.
"""
from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True, slots=True)
class Layer:
    number: int
    name: str
    package: str
    responsibility: str


LAYERS: Final[tuple[Layer, ...]] = (
    Layer(1, "API and transport", "app.api", "Versioned HTTP routes and transport"),
    Layer(2, "Request controllers", "app.controllers", "Request-to-service mapping"),
    Layer(3, "Request and response contracts", "app.schemas", "Validation and serialization"),
    Layer(4, "Identity and permissions", "app.security", "Authentication, RBAC and tenant context"),
    Layer(5, "Domain services", "app.services", "Business workflows and policy decisions"),
    Layer(6, "Multi-agent orchestration", "app.orchestration", "Graphs, handoffs, checkpoint and review"),
    Layer(7, "Specialist agents", "app.agents", "Recruitment-specialized agent implementations"),
    Layer(8, "Knowledge and retrieval", "app.rag", "Grounded context and document retrieval"),
    Layer(9, "Model inference", "app.inference", "Local model gateway and model execution"),
    Layer(10, "Recruitment guardrails", "app.guardrails", "Fairness, approval, safety and output checks"),
    Layer(11, "Integrations and persistence", "app.repositories", "Scoped database and integration access"),
    Layer(12, "Operations and observability", "app.observability", "Metrics, audit and health insights"),
)


def validate_architecture() -> None:
    """Fail early if the architecture manifest has gaps or duplicate packages."""
    if tuple(layer.number for layer in LAYERS) != tuple(range(1, 13)):
        raise RuntimeError("TalentX architecture must define layers 1–12")
    if len({layer.package for layer in LAYERS}) != len(LAYERS):
        raise RuntimeError("TalentX architecture has duplicate package owners")
