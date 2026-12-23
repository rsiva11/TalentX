"""Read organization membership from MongoDB; never trust token role claims."""
from bson import ObjectId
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
