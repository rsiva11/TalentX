"""MongoDB job persistence with tenant-bound filters and atomic state transitions."""
from datetime import datetime, timezone

from bson import ObjectId 
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName
from app.schemas.job_schema import JobStatus


class JobRepository:
    def __init__(self, database: AsyncDatabase):
        self.collection = database[CollectionName.JOBS.value]

    async def create(self, tenant_id: ObjectId, author_id: ObjectId, fields: dict) -> dict:
        now = datetime.now(timezone.utc)
        doc = {
            **fields, "tenant_id": tenant_id, "created_by": author_id,
            "status": JobStatus.DRAFT.value, "published_at": None,
            "closed_at": None, "created_at": now, "updated_at": now,
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def get(self, tenant_id: ObjectId, job_id: ObjectId) -> dict | None:
        return await self.collection.find_one({"_id": job_id, "tenant_id": tenant_id})

    async def list(self, tenant_id: ObjectId, status: JobStatus | None,
                   limit: int, offset: int) -> tuple[list[dict], int]:
        selector = {"tenant_id": tenant_id}
        if status is not None:
            selector["status"] = status.value
        total = await self.collection.count_documents(selector)
        docs = await self.collection.find(selector).sort(
            [("created_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return docs, total

    async def edit(self, tenant_id: ObjectId, job_id: ObjectId, changes: dict) -> dict | None:
        return await self.collection.find_one_and_update(
            {"_id": job_id, "tenant_id": tenant_id,
             "status": {"$in": [JobStatus.DRAFT.value, JobStatus.PUBLISHED.value]}},
            {"$set": {**changes, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )

    async def transition(self, tenant_id: ObjectId, job_id: ObjectId,
                         old: JobStatus, new: JobStatus) -> dict | None:
        now = datetime.now(timezone.utc)
        changed = {"status": new.value, "updated_at": now}
        if new == JobStatus.PUBLISHED:
            changed["published_at"] = now
        elif new == JobStatus.CLOSED:
            changed["closed_at"] = now
        return await self.collection.find_one_and_update(
            {"_id": job_id, "tenant_id": tenant_id, "status": old.value},
            {"$set": changed},
            return_document=ReturnDocument.AFTER,
        )

    async def get_published(self, job_id: ObjectId) -> dict | None:
        """Only public published jobs from approved organizations are matchable."""
        job = await self.collection.find_one({"_id": job_id, "status": "published"})
        if job is None:
            return None
        from app.database.collections import CollectionName
        approved = await self.collection.database[CollectionName.ORGANIZATIONS.value].find_one(
            {"_id": job["tenant_id"], "status": "approved"}, projection={"_id": 1}
        )
        return job if approved is not None else None
