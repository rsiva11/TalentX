"""Candidate-owned profiles; the account ObjectId is the unique profile key."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument 
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName
from app.security.candidate_access import candidate_owner_id


class CandidateRepository:
    def __init__(self, database: AsyncDatabase):
        self.collection = database[CollectionName.CANDIDATES.value]

    async def create(self, owner: ObjectId, fields: dict) -> dict:
        now = datetime.now(timezone.utc)
        document = {**fields, "_id": candidate_owner_id(owner), "created_at": now, "updated_at": now}
        await self.collection.insert_one(document)
        return document

    async def get(self, owner: ObjectId) -> dict | None:
        return await self.collection.find_one({"_id": candidate_owner_id(owner)})

    async def update(self, owner: ObjectId, fields: dict) -> dict | None:
        if set(fields) - {"headline", "summary", "bio", "location", "open_to_work", "skills", "education", "experience"}:
            raise ValueError("Unexpected candidate profile fields")
        return await self.collection.find_one_and_update(
            {"_id": candidate_owner_id(owner)},
            {"$set": {**fields, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )

    async def set_picture(self, owner: ObjectId, picture_id: ObjectId) -> dict | None:
        return await self.collection.find_one_and_update(
            {"_id": candidate_owner_id(owner)},
            {"$set": {"profile_picture_id": picture_id, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.BEFORE,
        )

    async def clear_picture(self, owner: ObjectId) -> dict | None:
        return await self.collection.find_one_and_update(
            {"_id": candidate_owner_id(owner), "profile_picture_id": {"$exists": True}},
            {"$unset": {"profile_picture_id": ""},
             "$set": {"updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.BEFORE,
        )

    async def delete(self, owner: ObjectId) -> bool:
        result = await self.collection.delete_one({"_id": candidate_owner_id(owner)})
        return result.deleted_count == 1
