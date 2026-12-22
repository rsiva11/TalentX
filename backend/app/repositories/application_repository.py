"""Candidate-owned application records with tenant-aware unique submissions."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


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
            "candidate_id": candidate_id, "job_title": job["title"],
            "status": "submitted", "cover_letter": cover_letter,
            "submitted_at": now, "created_at": now, "updated_at": now,
        }
        result = await self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return document

    async def list_for_candidate(self, candidate_id: ObjectId,
                                 limit: int, offset: int) -> tuple[list[dict], int]:
        query = {"candidate_id": candidate_id}
        total = await self.collection.count_documents(query)
        items = await self.collection.find(query).sort(
            [("submitted_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return items, total

    async def get_for_candidate(self, candidate_id: ObjectId,
                                application_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "_id": application_id, "candidate_id": candidate_id,
        })
