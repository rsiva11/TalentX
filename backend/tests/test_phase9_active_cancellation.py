"""Cancellation supervisor and Mongo-backed service lifecycle integration tests."""
import asyncio
from datetime import datetime, timedelta, timezone
import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from langgraph.checkpoint.mongodb import MongoDBSaver
from pymongo import AsyncMongoClient, MongoClient

from app.orchestration.cancellation import WorkflowCancellationRequested, run_cancellable
from app.orchestration.workflows.recruitment_graph import build_recruitment_graph
from app.repositories.workflow_execution_repository import WorkflowExecutionRepository
from app.services.workflow_service import WorkflowService


class ActiveCancellationTests(unittest.IsolatedAsyncioTestCase):
    async def test_cancels_active_awaiting_agent(self):
        cancelled = asyncio.Event()
        entered = asyncio.Event()
        polls = 0

        async def active():
            entered.set()
            try:
                await asyncio.sleep(30)
            finally:
                cancelled.set()

        async def should_cancel():
            nonlocal polls
            polls += 1
            await entered.wait()
            return True

        with self.assertRaises(WorkflowCancellationRequested):
            await run_cancellable(
                active(), should_cancel=should_cancel,
                timeout_seconds=2, poll_interval_seconds=.01,
            )
        self.assertTrue(cancelled.is_set())
        self.assertGreaterEqual(polls, 1)

    async def test_does_not_cancel_successful_graph(self):
        async def should_cancel():
            return False

        result = await run_cancellable(
            asyncio.sleep(.01, result={"status": "ok"}),
            should_cancel=should_cancel,
            timeout_seconds=1, poll_interval_seconds=.005,
        )
        self.assertEqual(result["status"], "ok")

    async def test_timeout_cancels_active_work(self):
        cancelled = asyncio.Event()

        async def active():
            try:
                await asyncio.sleep(30)
            finally:
                cancelled.set()

        with self.assertRaises(TimeoutError):
            await run_cancellable(
                active(), should_cancel=lambda: asyncio.sleep(0, result=False),
                timeout_seconds=.03, poll_interval_seconds=.005,
            )
        self.assertTrue(cancelled.is_set())

    async def test_invalid_poll_budget_rejected(self):
        task = asyncio.sleep(0)
        try:
            with self.assertRaises(ValueError):
                await run_cancellable(task, should_cancel=AsyncMock(), poll_interval_seconds=0)
        finally:
            task.close()


@unittest.skipUnless(os.getenv("TALENTX_TEST_MONGO_URI"), "Mongo test service unavailable")
class MongoWorkflowServiceLifecycleTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        uri = os.environ["TALENTX_TEST_MONGO_URI"]
        self.database_name = "talentx_phase9_lifecycle_" + uuid4().hex
        self.async_client = AsyncMongoClient(uri, serverSelectionTimeoutMS=10000)
        self.sync_client = MongoClient(uri, serverSelectionTimeoutMS=10000)
        self.db = self.async_client[self.database_name]
        self.tenant = "tenant-1"
        self.application = "application-1"
        self.service = WorkflowService.__new__(WorkflowService)
        self.service.executions = WorkflowExecutionRepository(self.db)
        self.service._authorize = AsyncMock(
            return_value=SimpleNamespace(user_id="verified-recruiter"),
        )
        self.service.evidence = MagicMock()
        self.service.evidence.collect = AsyncMock(return_value={
            "application_id": self.application,
            "job_id": "job-1",
            "required_skills": ["Python"],
            "assessment_scores": [],
        })
        saver = MongoDBSaver(self.sync_client, db_name=self.database_name)

        def graph_for(tenant, thread_id):
            async def should_cancel():
                record = await self.service.executions.find(tenant, thread_id)
                return record["status"] in {"cancel_requested", "cancelled"}
            return build_recruitment_graph(
                checkpointer=saver, should_cancel=should_cancel,
            )

        self.service._graph = graph_for

    async def asyncTearDown(self):
        await self.async_client.drop_database(self.database_name)
        await self.async_client.close()
        self.sync_client.close()

    async def test_actual_service_start_review_and_metadata(self):
        await self.service.executions.ensure_indexes()
        started = await self.service.start("token", self.tenant, self.application)
        self.assertEqual(started["status"], "pending_review")
        self.assertTrue(started["report"]["advisory_only"])
        thread_id = started["thread_id"]
        record = await self.service.get("token", self.tenant, thread_id)
        self.assertEqual(record["status"], "pending_review")
        self.assertEqual(len(record["events"]), 4)

        reviewed = await self.service.review(
            "token", self.tenant, thread_id,
            SimpleNamespace(approved=True, note="Reviewed evidence"),
        )
        self.assertEqual(reviewed["status"], "acknowledged")
        persisted = await self.service.get("token", self.tenant, thread_id)
        self.assertEqual(persisted["status"], "acknowledged")
        self.assertEqual(len(persisted["events"]), 5)
        self.assertEqual(
            (await self.service.executions.find(self.tenant, thread_id))["reviewer_id"],
            "verified-recruiter",
        )

    async def test_cancelled_paused_workflow_cannot_resume(self):
        started = await self.service.start("token", self.tenant, self.application)
        thread_id = started["thread_id"]
        cancelled = await self.service.cancel("token", self.tenant, thread_id)
        self.assertEqual(cancelled["status"], "cancelled")
        from app.core.exceptions import BadRequestException

        with self.assertRaises(BadRequestException):
            await self.service.review(
                "token", self.tenant, thread_id,
                SimpleNamespace(approved=True, note="should fail"),
            )
        self.assertEqual(
            (await self.service.get("token", self.tenant, thread_id))["status"],
            "cancelled",
        )

    async def test_recovery_rehydrates_real_checkpoint(self):
        started = await self.service.start("token", self.tenant, self.application)
        thread_id = started["thread_id"]
        await self.service.executions.transition(
            self.tenant, thread_id, "pending_review", "recovery_required",
        )
        recovered = await self.service.recover("token", self.tenant, thread_id)
        self.assertEqual(recovered["status"], "pending_review")

    async def test_abandoned_running_workflow_rehydrates_checkpoint(self):
        started = await self.service.start("token", self.tenant, self.application)
        thread_id = started["thread_id"]
        await self.service.executions.transition(
            self.tenant, thread_id, "pending_review", "running",
        )
        await self.service.executions.collection.update_one(
            {"_id": thread_id, "tenant_id": self.tenant},
            {"$set": {"updated_at": datetime.now(timezone.utc) - timedelta(minutes=10)}},
        )
        recovered = await self.service.recover("token", self.tenant, thread_id)
        self.assertEqual(recovered["status"], "pending_review")

    async def test_stale_cancel_request_becomes_cancelled_without_replay(self):
        started = await self.service.start("token", self.tenant, self.application)
        thread_id = started["thread_id"]
        await self.service.executions.transition(
            self.tenant, thread_id, "pending_review", "running",
        )
        await self.service.executions.transition(
            self.tenant, thread_id, "running", "cancel_requested",
        )
        await self.service.executions.collection.update_one(
            {"_id": thread_id, "tenant_id": self.tenant},
            {"$set": {"updated_at": datetime.now(timezone.utc) - timedelta(minutes=10)}},
        )
        recovered = await self.service.recover("token", self.tenant, thread_id)
        self.assertEqual(recovered["status"], "cancelled")
        self.assertEqual(
            (await self.service.executions.find(self.tenant, thread_id))["status"],
            "cancelled",
        )

    async def test_recent_running_workflow_cannot_be_stolen_by_recovery(self):
        started = await self.service.start("token", self.tenant, self.application)
        thread_id = started["thread_id"]
        await self.service.executions.transition(
            self.tenant, thread_id, "pending_review", "running",
        )
        from app.core.exceptions import BadRequestException

        with self.assertRaises(BadRequestException):
            await self.service.recover("token", self.tenant, thread_id)
        self.assertEqual(
            (await self.service.executions.find(self.tenant, thread_id))["status"],
            "running",
        )

    async def test_other_tenant_cannot_reconcile_abandoned_workflow(self):
        started = await self.service.start("token", self.tenant, self.application)
        thread_id = started["thread_id"]
        await self.service.executions.transition(
            self.tenant, thread_id, "pending_review", "running",
        )
        await self.service.executions.collection.update_one(
            {"_id": thread_id, "tenant_id": self.tenant},
            {"$set": {"updated_at": datetime.now(timezone.utc) - timedelta(minutes=10)}},
        )
        self.assertIsNone(
            await self.service.executions.reconcile_stale("unrelated-tenant", thread_id),
        )
        self.assertEqual(
            (await self.service.executions.find(self.tenant, thread_id))["status"],
            "running",
        )
