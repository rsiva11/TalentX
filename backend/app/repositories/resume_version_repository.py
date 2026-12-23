"""Candidate-owned editable resume drafts stored independently of uploaded documents."""
from datetime import datetime, timezone
 
from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


class ResumeVersionRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.RESUME_VERSIONS.value]

    async def create(self, owner: ObjectId, data: dict) -> dict:
        now = datetime.now(timezone.utc)
        record = {**data, "candidate_id": owner, "created_at": now, "updated_at": now}
        result = await self.collection.insert_one(record)
        record["_id"] = result.inserted_id
        return record

    async def get(self, owner: ObjectId, draft_id: ObjectId) -> dict | None:
        return await self.collection.find_one({"_id": draft_id, "candidate_id": owner})

    async def list(self, owner: ObjectId) -> list[dict]:
        return await self.collection.find({"candidate_id": owner}).sort(
            [("updated_at", -1), ("_id", -1)]
        ).limit(100).to_list(length=100)

    async def update(self, owner: ObjectId, draft_id: ObjectId, data: dict) -> dict | None:
        return await self.collection.find_one_and_update(
            {"_id": draft_id, "candidate_id": owner},
            {"$set": {**data, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )
