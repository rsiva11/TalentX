"""Cross-worker, cooperative cancellation tests for durable recruitment graphs."""
import asyncio
import os
import unittest
from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from langgraph.checkpoint.memory import InMemorySaver
from pymongo import AsyncMongoClient

from app.orchestration.workflows.recruitment_graph import (
    WorkflowCancellationRequested, build_recruitment_graph,
)
from app.repositories.workflow_execution_repository import WorkflowExecutionRepository


class NodeBoundaryCancellationTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancellation_before_first_node_prevents_evaluators(self):
        calls = 0

        async def cancelled():
            nonlocal calls
            calls += 1
            return True

        graph = build_recruitment_graph(
            checkpointer=InMemorySaver(), should_cancel=cancelled,
        )
        with self.assertRaises(WorkflowCancellationRequested):
            await graph.ainvoke(
                {"evidence": {"application_id": "app", "job_id": "job"}},
                {"configurable": {"thread_id": str(uuid4())}},
            )
        self.assertGreaterEqual(calls, 1)

    async def test_cancel_after_parallel_evaluators_blocks_moderator(self):
        calls = 0

        async def cancelled():
            nonlocal calls
            calls += 1
            # Parallel evaluators read the status first; the skeptical node
            # sees a cancellation requested after that parallel stage.
            return calls > 2

        graph = build_recruitment_graph(
            checkpointer=InMemorySaver(), should_cancel=cancelled,
        )
        config = {"configurable": {"thread_id": str(uuid4())}}
        with self.assertRaises(WorkflowCancellationRequested):
            await graph.ainvoke(
                {"evidence": {"application_id": "app", "job_id": "job"}},
                config,
            )
        state = await graph.aget_state(config)
        self.assertIn("technical", state.values)
        self.assertIn("collaboration", state.values)
        self.assertNotIn("report", state.values)

    async def test_service_acknowledges_cross_worker_cancellation(self):
        from app.services.workflow_service import WorkflowService

        service = WorkflowService.__new__(WorkflowService)
        service._authorize = AsyncMock(
            return_value=SimpleNamespace(user_id="recruiter"),
        )
        service.evidence = MagicMock()
        service.evidence.collect = AsyncMock(return_value={
            "application_id": "app", "job_id": "job",
        })
        service.executions = MagicMock()
        service.executions.create = AsyncMock()
        service.executions.transition = AsyncMock(
            return_value={"status": "cancelled"},
        )
        graph = MagicMock()
        graph.ainvoke = AsyncMock(side_effect=WorkflowCancellationRequested())
        service._graph = MagicMock(return_value=graph)

        result = await service.start("token", "tenant", "application")
        self.assertEqual(result["status"], "cancelled")
        self.assertNotIn("report", result)
        self.assertEqual(
            service.executions.transition.await_args.args[2:],
            ("cancel_requested", "cancelled"),
        )


@unittest.skipUnless(os.getenv("TALENTX_TEST_MONGO_URI"), "MongoDB service unavailable")
class CrossWorkerMongoTests(unittest.IsolatedAsyncioTestCase):
    async def test_worker_b_sees_worker_a_cancellation_before_agent_work(self):
        uri = os.environ["TALENTX_TEST_MONGO_URI"]
        db_name = "talentx_phase9_cancel_" + uuid4().hex
        worker_a = AsyncMongoClient(uri, serverSelectionTimeoutMS=10000)
        worker_b = AsyncMongoClient(uri, serverSelectionTimeoutMS=10000)
        try:
            writer = WorkflowExecutionRepository(worker_a[db_name])
            reader = WorkflowExecutionRepository(worker_b[db_name])
            thread_id = str(uuid4())
            await writer.create(
                tenant_id="tenant", thread_id=thread_id,
                application_id="application", initiated_by="recruiter",
            )
            await writer.transition(
                "tenant", thread_id, "running", "cancel_requested",
            )

            async def should_cancel():
                execution = await reader.find("tenant", thread_id)
                return execution["status"] == "cancel_requested"

            graph = build_recruitment_graph(
                checkpointer=InMemorySaver(), should_cancel=should_cancel,
            )
            with self.assertRaises(WorkflowCancellationRequested):
                await graph.ainvoke(
                    {"evidence": {"application_id": "app", "job_id": "job"}},
                    {"configurable": {"thread_id": thread_id}},
                )
            self.assertEqual(
                (await reader.find("tenant", thread_id))["status"],
                "cancel_requested",
            )
        finally:
            await worker_a.drop_database(db_name)
            await worker_a.close()
            await worker_b.close()
