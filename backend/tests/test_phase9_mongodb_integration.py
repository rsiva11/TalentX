"""Mongo-backed checkpoint persistence and metadata transition integration tests."""
import os
import unittest
from uuid import uuid4

from langgraph.checkpoint.mongodb import MongoDBSaver
from langgraph.types import Command
from pymongo import AsyncMongoClient, MongoClient

from app.orchestration.workflows.recruitment_graph import build_recruitment_graph
from app.repositories.workflow_execution_repository import WorkflowExecutionRepository


@unittest.skipUnless(os.getenv("TALENTX_TEST_MONGO_URI"), "Mongo test service unavailable")
class MongoCheckpointTests(unittest.IsolatedAsyncioTestCase):
    async def test_checkpoint_survives_graph_reconstruction(self):
        uri = os.environ["TALENTX_TEST_MONGO_URI"]
        database = "talentx_phase9_" + uuid4().hex
        client = MongoClient(uri, serverSelectionTimeoutMS=10000)
        try:
            saver = MongoDBSaver(client, db_name=database)
            thread_id = str(uuid4())
            config = {"configurable": {"thread_id": thread_id}}
            graph_one = build_recruitment_graph(checkpointer=saver)
            await graph_one.ainvoke({
                "evidence": {
                    "application_id": str(uuid4()), "job_id": str(uuid4()),
                    "required_skills": ["Python"], "assessment_scores": [],
                }
            }, config)
            self.assertEqual((await graph_one.aget_state(config)).next, ("human_review",))

            # New compiled graph, same Mongo-backed persisted checkpoint.
            graph_two = build_recruitment_graph(checkpointer=MongoDBSaver(client, db_name=database))
            self.assertEqual((await graph_two.aget_state(config)).next, ("human_review",))
            output = await graph_two.ainvoke(Command(resume={
                "approved": True, "reviewer_id": "verified-recruiter",
            }), config)
            self.assertEqual(output["status"], "acknowledged")
            self.assertEqual((await graph_two.aget_state(config)).next, ())
        finally:
            client.drop_database(database)
            client.close()

    async def test_tenant_scoped_execution_transitions(self):
        uri = os.environ["TALENTX_TEST_MONGO_URI"]
        database = "talentx_phase9_" + uuid4().hex
        client = AsyncMongoClient(uri, serverSelectionTimeoutMS=10000)
        try:
            repo = WorkflowExecutionRepository(client[database])
            thread_id = str(uuid4())
            await repo.create(
                tenant_id="tenant-one", thread_id=thread_id,
                application_id="application", initiated_by="recruiter",
            )
            self.assertIsNone(await repo.find("tenant-two", thread_id))
            self.assertIsNone(await repo.transition(
                "tenant-two", thread_id, "running", "pending_review",
            ))
            updated = await repo.transition(
                "tenant-one", thread_id, "running", "pending_review",
            )
            self.assertEqual(updated["status"], "pending_review")
            self.assertIsNone(await repo.transition(
                "tenant-one", thread_id, "running", "pending_review",
            ))
        finally:
            await client.drop_database(database)
            await client.close()

    async def test_terminal_transition_cannot_overwrite_cancellation(self):
        uri = os.environ["TALENTX_TEST_MONGO_URI"]
        database = "talentx_phase9_" + uuid4().hex
        client = AsyncMongoClient(uri, serverSelectionTimeoutMS=10000)
        try:
            repo = WorkflowExecutionRepository(client[database])
            thread_id = str(uuid4())
            await repo.create(
                tenant_id="tenant", thread_id=thread_id,
                application_id="application", initiated_by="recruiter",
            )
            requested = await repo.transition(
                "tenant", thread_id, "running", "cancel_requested",
            )
            self.assertIsNotNone(requested)
            self.assertIsNone(await repo.finish(
                "tenant", thread_id, "pending_review", expected="running",
            ))
            cancelled = await repo.finish(
                "tenant", thread_id, "cancelled",
                expected="cancel_requested",
            )
            self.assertEqual(cancelled["status"], "cancelled")
            self.assertIsNone(await repo.finish(
                "tenant", thread_id, "acknowledged", expected="resuming",
            ))
        finally:
            await client.drop_database(database)
            await client.close()
