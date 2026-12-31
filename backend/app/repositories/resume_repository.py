"""Candidate-owned resume metadata. Never use tenant membership for private resumes."""
from datetime import datetime, timezone
 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName
from app.security.candidate_access import candidate_owner_id, candidate_resource_id


class ResumeRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.RESUMES.value]

    async def create(self, candidate_id: ObjectId, fields: dict) -> dict:
        now = datetime.now(timezone.utc)
        document = {
            **fields, "candidate_id": candidate_owner_id(candidate_id), "created_at": now,
            "updated_at": now,
        }
        result = await self.collection.insert_one(document)
        document["_id"] = result.inserted_id
        return document

    async def get(self, candidate_id: ObjectId, resume_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "_id": candidate_resource_id(resume_id), "candidate_id": candidate_owner_id(candidate_id),
        })

    async def list(self, candidate_id: ObjectId, limit: int,
                   offset: int) -> tuple[list[dict], int]:
        query = {"candidate_id": candidate_owner_id(candidate_id)}
        total = await self.collection.count_documents(query)
        items = await self.collection.find(query).sort(
            [("created_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return items, total

    async def delete(self, candidate_id: ObjectId, resume_id: ObjectId) -> bool:
        result = await self.collection.delete_one({
            "_id": candidate_resource_id(resume_id), "candidate_id": candidate_owner_id(candidate_id),
        })
        return result.deleted_count == 1

    async def save_processing(self, candidate_id: ObjectId, resume_id: ObjectId,
                              sha256: str, processing: dict) -> bool:
        result = await self.collection.update_one(
            {"_id": candidate_resource_id(resume_id), "candidate_id": candidate_owner_id(candidate_id), "sha256": sha256},
            {"$set": {"processing": processing, "updated_at": datetime.now(timezone.utc)}},
        )
        return result.matched_count == 1

    async def mark_indexed(self, candidate_id: ObjectId, resume_id: ObjectId,
                           sha256: str) -> bool:
        result = await self.collection.update_one(
            {"_id": candidate_resource_id(resume_id), "candidate_id": candidate_owner_id(candidate_id), "sha256": sha256,
             "processing.index_status": "pending"},
            {"$set": {"processing.index_status": "indexed",
                      "updated_at": datetime.now(timezone.utc)}},
        )
        return result.matched_count == 1
