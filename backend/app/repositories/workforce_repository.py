"""Bounded tenant-specific recruiter membership reads and updates."""
from datetime import datetime, timezone
from pymongo import ReturnDocument
from app.database.collections import CollectionName

class WorkforceRepository:
    def __init__(self, db):
        self.members = db[CollectionName.MEMBERSHIPS.value]
        self.users = db[CollectionName.USERS.value]

    @staticmethod
    def selector(tenant):
        return {"tenant_id": tenant, "role": "recruiter", "status": {"$in": ["active", "suspended"]}}

    async def list(self, tenant, limit, offset):
        query = self.selector(tenant)
        rows = await self.members.find(query).sort("_id", 1).skip(offset).limit(limit).to_list(length=limit)
        return rows, await self.members.count_documents(query)

    async def user(self, user_id):
        return await self.users.find_one({"_id": user_id, "account_type": "hr", "platform_role": None}, projection={"full_name": 1, "email": 1, "is_active": 1})

    async def update(self, tenant, member_id, status, department):
        return await self.members.find_one_and_update(
            {**self.selector(tenant), "_id": member_id},
            {"$set": {"status": status, "department": department, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )
