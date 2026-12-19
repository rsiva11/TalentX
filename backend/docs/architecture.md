# TalentX architecture foundation

The application follows explicit API -> Controller -> Service -> Repository
boundaries. Pydantic schemas validate input/output. Dependencies resolve
the active database, Redis, configuration, and business services.

## Twelve-layer ownership map

| Layer | Owner | Responsibility |
| --- | --- | --- |
| 1. API and transport | `app.api` | HTTP routes and versioning |
| 2. Request controllers | `app.controllers` | Mapping validated requests to services |
| 3. Request/response contracts | `app.schemas` | Pydantic validation and serialization |
| 4. Identity and permissions | `app.security` | Authentication, RBAC and tenant isolation |
| 5. Domain services | `app.services` | Business rules and authorized workflows |
| 6. Multi-agent orchestration | `app.orchestration` | LangGraph execution, handoffs and review |
| 7. Specialist agents | `app.agents` | Role-specific recruitment agents |
| 8. Knowledge/retrieval | `app.rag` | Grounded retrieval and supporting evidence |
| 9. Model inference | `app.inference` | Local-model gateway, execution and contracts |
| 10. Recruitment guardrails | `app.guardrails` | Fairness, protected attributes, human decisions |
| 11. Integrations/persistence | `app.repositories` | Tenant-scoped storage, MongoDB and external tools |
| 12. Operations/observability | `app.observability` | Health, metrics, traces and audit signals |

**Inference engineering is cross-cutting**, not a thirteenth layer.
The inference package contains latency, throughput, quality, cost, fallback
and model-provider components.

**Email MCP is an integration**, not an unrestricted agent capability.
Tool invocation must pass tool permissions, tenant checks, side-effect review,
and (when applicable) human approval before any email is sent.

**Status:** The ownership map is established and request ID / security-header
middleware is wired into the application. Many agent, guardrail, inference,
RBAC, and observability modules are still empty; the registry is not a claim
that those services are implemented. No recruitment decision should be
automated or exposed until policy enforcement is in place.
