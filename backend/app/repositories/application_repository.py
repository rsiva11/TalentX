"""Candidate-owned application records with tenant-aware unique submissions."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase
from pymongo import ReturnDocument

from app.database.collections import CollectionName
from app.security.candidate_access import candidate_owner_id, candidate_resource_id
from app.guardrails.recruitment.human_approval_guard import require_reason
 

class ApplicationRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.APPLICATIONS.value]
        self.jobs = db[CollectionName.JOBS.value]
        self.organizations = db[CollectionName.ORGANIZATIONS.value]

    async def open_job(self, job_id: ObjectId) -> dict | None:
        job = await self.jobs.find_one({"_id": job_id, "status": "published"})
        if job is None:
            return None
        approved = await self.organizations.find_one({
            "_id": job["tenant_id"], "status": "approved",
        }, projection={"_id": 1})
        return job if approved else None

    async def create(self, *, job: dict, candidate_id: ObjectId,
                     cover_letter: str) -> dict:
        now = datetime.now(timezone.utc)
        document = {
            "tenant_id": job["tenant_id"], "job_id": job["_id"],
            "candidate_id": candidate_owner_id(candidate_id), "job_title": job["title"],
            "status": "submitted", "cover_letter": cover_letter,
            "submitted_at": now, "created_at": now, "updated_at": now,
            "status_history": [{"status": "submitted", "changed_at": now}],
        }
        result = await self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return document

    async def list_for_candidate(self, candidate_id: ObjectId,
                                 limit: int, offset: int) -> tuple[list[dict], int]:
        query = {"candidate_id": candidate_owner_id(candidate_id)}
        total = await self.collection.count_documents(query)
        items = await self.collection.find(query).sort(
            [("submitted_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return items, total

    async def get_for_candidate(self, candidate_id: ObjectId,
                                application_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "_id": candidate_resource_id(application_id), "candidate_id": candidate_owner_id(candidate_id),
        })

    async def list_for_organization(self, tenant_id: ObjectId, job_id: ObjectId | None,
                                    status: str | None, limit: int, offset: int) -> tuple[list[dict], int]:
        query: dict = {"tenant_id": tenant_id}
        if job_id is not None:
            query["job_id"] = job_id
        if status is not None:
            query["status"] = status
        count = await self.collection.count_documents(query)
        docs = await self.collection.find(query).sort(
            [("submitted_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return docs, count

    async def get_for_organization(self, tenant_id: ObjectId, application_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "_id": application_id, "tenant_id": tenant_id,
        })

    async def change_status(self, tenant_id: ObjectId, application_id: ObjectId,
                            from_status: str, to_status: str, *, actor_id: ObjectId, reason: str | None = None) -> dict | None:
        if not isinstance(actor_id, ObjectId):
            raise ValueError("Human actor required")
        if to_status == "rejected":
            require_reason(reason)
        now = datetime.now(timezone.utc)
        return await self.collection.find_one_and_update(
            {"_id": application_id, "tenant_id": tenant_id, "status": from_status},
            {"$set": {"status": to_status, "updated_at": now},
             "$push": {"status_history": {"status": to_status, "changed_at": now, "changed_by": actor_id, "reason": reason}}},
            return_document=ReturnDocument.AFTER,
        )
