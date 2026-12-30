"""Tenant-isolated metadata; LangGraph checkpoints live in MongoDB saver."""
from datetime import datetime, timedelta, timezone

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

    async def reconcile_stale(self, tenant_id, thread_id, *, stale_after_seconds=300):
        """Reconcile abandoned work using a compare-and-swap time boundary.

        Active workers update state within 120s (start) or 60s (review).
        Never replay a potentially committed graph action.
        """
        if stale_after_seconds < 240:
            raise ValueError("Recovery safety window must be at least 240 seconds")
        cutoff = utcnow() - timedelta(seconds=stale_after_seconds)
        return await self.collection.find_one_and_update(
            {
                "_id": thread_id,
                "tenant_id": str(tenant_id),
                "status": {"$in": ["running", "resuming", "cancel_requested"]},
                "updated_at": {"$lte": cutoff},
            },
            [
                {"$set": {
                    "status": {
                        "$cond": [
                            {"$eq": ["$status", "cancel_requested"]},
                            "cancelled", "recovery_required",
                        ]
                    },
                    "updated_at": "$$NOW",
                }},
            ],
            return_document=ReturnDocument.AFTER,
        )
