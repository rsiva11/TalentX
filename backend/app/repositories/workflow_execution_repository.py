"""Tenant-isolated metadata; LangGraph checkpoints live in MongoDB saver."""
from datetime import datetime, timezone

from pymongo import ReturnDocument


def utcnow():
    return datetime.now(timezone.utc)


class WorkflowExecutionRepository:
    def __init__(self, db):
        self.collection = db["workflow_executions"]

    async def ensure_indexes(self):
        await self.collection.create_index(
            [("tenant_id", 1), ("thread_id", 1)], unique=True,
        )

    async def create(self, *, tenant_id, thread_id, application_id, initiated_by):
        await self.collection.insert_one({
            "_id": thread_id, "tenant_id": str(tenant_id),
            "thread_id": thread_id, "application_id": str(application_id),
            "initiated_by": str(initiated_by), "status": "running",
            "created_at": utcnow(), "updated_at": utcnow(),
            "attempts": 1, "events": [],
        })

    async def find(self, tenant_id, thread_id):
        return await self.collection.find_one({
            "_id": thread_id, "tenant_id": str(tenant_id),
        })

    async def transition(self, tenant_id, thread_id, expected, new_status, **fields):
        return await self.collection.find_one_and_update(
            {"_id": thread_id, "tenant_id": str(tenant_id), "status": expected},
            {"$set": {"status": new_status, "updated_at": utcnow(), **fields}},
            return_document=ReturnDocument.AFTER,
        )

    async def finish(self, tenant_id, thread_id, status, *, expected=None, **fields):
        """Compare-and-swap a terminal/recovery transition.

        Never overwrite cancellation or a concurrently completed review.
        """
        if expected is None:
            raise ValueError("Expected current state is required")
        return await self.transition(
            tenant_id, thread_id, expected, status, **fields,
        )
