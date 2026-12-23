"""Read organization membership from MongoDB; never trust token role claims."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase 

from app.database.collections import CollectionName


class MembershipRepository:
    def __init__(self, database: AsyncDatabase):
        self.database = database
        self.collection = database[CollectionName.MEMBERSHIPS.value]

    async def active_membership(self, user_id: ObjectId, tenant_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "user_id": user_id, "tenant_id": tenant_id, "status": "active",
        })

    async def active_memberships(self, user_id: ObjectId) -> list[dict]:
        return await self.collection.find({
            "user_id": user_id, "status": "active",
        }).to_list(length=100)

    async def list_recruiters(self, tenant_id: ObjectId, limit: int, offset: int) -> tuple[list[dict], int]:
        """Only HR memberships of the selected tenant are returned."""
        selector = {
            "tenant_id": tenant_id,
            "role": "recruiter",
            "status": {"$in": ["active", "inactive"]},
        }
        total = await self.collection.count_documents(selector)
        records = await (
            self.collection.find(selector)
            .sort([("created_at", -1), ("_id", -1)])
            .skip(offset)
            .limit(limit)
            .to_list(length=limit)
        )
        return records, total

    async def set_recruiter_status(
        self, tenant_id: ObjectId, user_id: ObjectId, status: str,
    ) -> dict | None:
        """Atomically change only an HR membership in this company."""
        previous = "active" if status == "inactive" else "inactive"
        return await self.collection.find_one_and_update(
            {
                "tenant_id": tenant_id, "user_id": user_id,
                "role": "recruiter", "status": previous,
            },
            {"$set": {"status": status, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )

