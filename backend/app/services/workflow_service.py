"""Recruiter-authorized durable recruitment workflows, no autonomous hiring."""
from __future__ import annotations

import asyncio
import logging
import time
from uuid import uuid4

from langgraph.types import Command

from app.agents.debate_panel.schemas import PanelEvidence
from app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from app.orchestration.cancellation import WorkflowCancellationRequested, run_cancellable
from app.orchestration.checkpoint_manager import get_checkpoint_saver
from app.orchestration.state import ApprovalDecision
from app.orchestration.workflows.recruitment_graph import build_recruitment_graph
from app.repositories.evaluation_repository import EvaluationEvidenceRepository
from app.repositories.workflow_execution_repository import WorkflowExecutionRepository
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context

logger = logging.getLogger(__name__)


class WorkflowService:
    def __init__(self, db):
        self.db = db
        self.evidence = EvaluationEvidenceRepository(db)
        self.executions = WorkflowExecutionRepository(db)

    async def _authorize(self, token, tenant_id):
        actor = await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.APPLICATIONS_REVIEW,
        )
        if actor.role != OrganizationRole.RECRUITER:
            raise ForbiddenException("Recruiter role required")
        return actor

    async def _should_cancel(self, tenant_id, thread_id):
        record = await self.executions.find(tenant_id, thread_id)
        if record is None:
            raise NotFoundException("Workflow not found")
        return record["status"] in {"cancel_requested", "cancelled"}

    def _graph(self, tenant_id, thread_id):
        async def should_cancel():
            return await self._should_cancel(tenant_id, thread_id)

        return build_recruitment_graph(
            checkpointer=get_checkpoint_saver(), should_cancel=should_cancel,
        )

    @staticmethod
    def _config(thread_id: str):
        return {"configurable": {"thread_id": thread_id}, "recursion_limit": 20}

    async def start(self, token, tenant_id, application_id):
        actor = await self._authorize(token, tenant_id)
        raw = await self.evidence.collect(tenant_id, application_id)
        if raw is None:
            raise NotFoundException("Application evidence not found")
        validated = PanelEvidence.model_validate(raw)
        thread_id = str(uuid4())
        await self.executions.create(
            tenant_id=tenant_id, thread_id=thread_id,
            application_id=application_id, initiated_by=actor.user_id,
        )
        started = time.monotonic()
        try:
            graph = self._graph(tenant_id, thread_id)
            output = await run_cancellable(
                graph.ainvoke(
                    {"evidence": validated.model_dump(mode="json"), "status": "running"},
                    self._config(thread_id),
                ),
                should_cancel=lambda: self._should_cancel(tenant_id, thread_id),
                timeout_seconds=120,
            )
            state = await graph.aget_state(self._config(thread_id))
            if "human_review" not in state.next:
                raise RuntimeError("Workflow did not reach human review checkpoint")
            updated = await self.executions.transition(
                tenant_id, thread_id, "running", "pending_review",
                agent_nodes=["technical_evaluator", "collaboration_evaluator",
                             "skeptical_auditor", "moderator"],
                events=output.get("events", [])[:20],
                execution_duration_ms=int((time.monotonic() - started) * 1000),
            )
            if updated is None:
                cancelled = await self.executions.transition(
                    tenant_id, thread_id, "cancel_requested", "cancelled",
                )
                if cancelled is not None:
                    return {"thread_id": thread_id, "status": "cancelled",
                            "advisory_only": True}
                raise RuntimeError("Workflow execution status changed concurrently")
            return {"thread_id": thread_id, "status": "pending_review",
                    "report": output.get("report"), "advisory_only": True}
        except WorkflowCancellationRequested:
            updated = await self.executions.transition(
                tenant_id, thread_id, "cancel_requested", "cancelled",
            )
            if updated is None:
                raise RuntimeError("Workflow cancellation state changed concurrently")
            return {"thread_id": thread_id, "status": "cancelled",
                    "advisory_only": True}
        except asyncio.CancelledError:
            # Caller cancellation must not leave an indefinitely running record.
            await self.executions.transition(
                tenant_id, thread_id, "running", "recovery_required",
            )
            await self.executions.transition(
                tenant_id, thread_id, "cancel_requested", "cancelled",
            )
            raise
        except Exception:
            logger.exception("Recruitment workflow failed: %s", thread_id)
            changed = await self.executions.transition(
                tenant_id, thread_id, "running", "recovery_required",
            )
            if changed is None:
                await self.executions.transition(
                    tenant_id, thread_id, "cancel_requested", "cancelled",
                )
            raise

    async def get(self, token, tenant_id, thread_id):
        await self._authorize(token, tenant_id)
        record = await self.executions.find(tenant_id, thread_id)
        if record is None:
            raise NotFoundException("Workflow not found")
        return {"thread_id": record["thread_id"], "status": record["status"],
                "application_id": record["application_id"],
                "initiated_by": record["initiated_by"],
                "execution_duration_ms": record.get("execution_duration_ms"),
                "events": record.get("events", [])}

    async def review(self, token, tenant_id, thread_id, body):
        actor = await self._authorize(token, tenant_id)
        decision = ApprovalDecision(
            approved=body.approved, note=body.note,
            reviewer_id=str(actor.user_id),
        )
        record = await self.executions.transition(
            tenant_id, thread_id, "pending_review", "resuming",
        )
        if record is None:
            raise BadRequestException("Workflow is not awaiting human review")
        try:
            graph = self._graph(tenant_id, thread_id)
            snapshot = await graph.aget_state(self._config(thread_id))
            if "human_review" not in snapshot.next:
                raise RuntimeError("Invalid approval checkpoint")
            output = await asyncio.wait_for(
                graph.ainvoke(
                    Command(resume=decision.model_dump(mode="json")),
                    self._config(thread_id),
                ),
                timeout=60,
            )
            if output.get("status") not in {"acknowledged", "review_declined"}:
                raise RuntimeError("Approval workflow did not complete")
            committed = await self.executions.finish(
                tenant_id, thread_id, output["status"], expected="resuming",
                reviewer_id=decision.reviewer_id,
                events=output.get("events", [])[:20],
            )
            if committed is None:
                raise RuntimeError("Workflow review status changed concurrently")
            return {"thread_id": thread_id, "status": output["status"],
                    "report": output["report"], "advisory_only": True}
        except asyncio.CancelledError:
            await self.executions.transition(
                tenant_id, thread_id, "resuming", "recovery_required",
            )
            raise
        except Exception:
            logger.exception("Workflow resume failed: %s", thread_id)
            await self.executions.transition(
                tenant_id, thread_id, "resuming", "recovery_required",
            )
            raise

    async def recover(self, token, tenant_id, thread_id):
        """Inspect checkpoint without replaying potentially committed side effects."""
        await self._authorize(token, tenant_id)
        record = await self.executions.transition(
            tenant_id, thread_id, "recovery_required", "recovering",
        )
        if record is None:
            stale = await self.executions.reconcile_stale(tenant_id, thread_id)
            if stale is not None and stale["status"] == "cancelled":
                return {"thread_id": thread_id, "status": "cancelled"}
            if stale is not None and stale["status"] == "recovery_required":
                record = await self.executions.transition(
                    tenant_id, thread_id, "recovery_required", "recovering",
                )
        if record is None:
            raise BadRequestException("Workflow does not require recovery")
        try:
            snapshot = await self._graph(tenant_id, thread_id).aget_state(self._config(thread_id))
            if "human_review" in snapshot.next:
                status = "pending_review"
            elif not snapshot.next and snapshot.values.get("status") in {
                "acknowledged", "review_declined"
            }:
                status = snapshot.values["status"]
            else:
                status = "recovery_required"
            committed = await self.executions.finish(
                tenant_id, thread_id, status, expected="recovering",
            )
            if committed is None:
                raise RuntimeError("Workflow recovery status changed concurrently")
            return {"thread_id": thread_id, "status": status}
        except asyncio.CancelledError:
            await self.executions.transition(
                tenant_id, thread_id, "recovering", "recovery_required",
            )
            raise
        except Exception:
            await self.executions.transition(
                tenant_id, thread_id, "recovering", "recovery_required",
            )
            raise

    async def cancel(self, token, tenant_id, thread_id):
        await self._authorize(token, tenant_id)
        record = await self.executions.transition(
            tenant_id, thread_id, "pending_review", "cancelled",
        )
        if record is not None:
            return {"thread_id": thread_id, "status": "cancelled"}
        record = await self.executions.transition(
            tenant_id, thread_id, "running", "cancel_requested",
        )
        if record is not None:
            # Running work is cooperatively cancelled at the next status boundary.
            return {"thread_id": thread_id, "status": "cancel_requested"}
        raise BadRequestException("Workflow cannot be cancelled in its current state")
