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

## Separation of concerns (implemented endpoints)

```text
HTTP request
  -> app.api (URL, authentication dependency, validation, HTTP response)
  -> app.controllers (request workflow delegation)
  -> app.services (domain rules, identity/tenant authorization)
  -> app.repositories (database queries scoped to permitted resources)
  -> MongoDB / other integrations
```

- `app.schemas` contains request/response contracts, not route-local business models.
- Routers build controllers through FastAPI `Depends`; route handlers must not
  instantiate services, query repositories, or access `controller.service`.
- Controllers do not bypass services to reach MongoDB. Services retain security,
  permission, and tenant checks.
- Raw download and file responses stay at the HTTP boundary; data reads and
  mutations are delegated through controllers.
- System health endpoints use the same API -> Controller -> Service split.
- Placeholder modules for future TalentX layers remain untouched; an empty
  module does not imply an implemented feature.

Boundary regression check (from `backend/`):

```bash
python -m pytest tests/test_route_boundaries.py
```

## Phase 5 company employee administration

Company administrators can list their active and inactive HR recruiter memberships
and deactivate/reactivate individual employees. These API operations **never**
accept role changes, mutate global user authentication status, or touch a
membership in a different tenant. HR accounts are created through the
organization admin's email invitation flow.

- `GET /api/v1/organizations/{tenant_id}/employees` (admin only).
- `PATCH /api/v1/organizations/{tenant_id}/employees/{employee_id}/status`
  with `{"status": "active"}` or `{"status": "inactive"}`.
- A deactivated membership immediately loses tenant access on subsequent
  `resolve_tenant_context` checks; restoring it requires company admin access.
