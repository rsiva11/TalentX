"""Tenant-scoped organization and employee persistence."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


class CompanyRepository:
    def __init__(self, db: AsyncDatabase):
        self.organizations = db[CollectionName.ORGANIZATIONS.value]
        self.memberships = db[CollectionName.MEMBERSHIPS.value]
        self.users = db[CollectionName.USERS.value]

    async def company(self, tenant_id: ObjectId) -> dict | None:
        return await self.organizations.find_one({"_id": tenant_id, "status": "approved"})

    async def update_company(self, tenant_id: ObjectId, changes: dict) -> dict | None:
        return await self.organizations.find_one_and_update(
            {"_id": tenant_id, "status": "approved"},
            {"$set": {**changes, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )

    async def employee(self, tenant_id: ObjectId, membership_id: ObjectId) -> dict | None:
        return await self.memberships.find_one({
            "_id": membership_id, "tenant_id": tenant_id,
            "role": {"$in": ["organization_admin", "recruiter"]},
            "status": {"$in": ["active", "suspended"]},
        })

    async def list_employees(self, tenant_id: ObjectId, limit: int, offset: int) -> tuple[list[dict], int]:
        selector = {
            "tenant_id": tenant_id,
            "role": {"$in": ["organization_admin", "recruiter"]},
            "status": {"$in": ["active", "suspended"]},
        }
        total = await self.memberships.count_documents(selector)
        items = await self.memberships.find(selector).sort([("created_at", 1), ("_id", 1)]).skip(offset).limit(limit).to_list(length=limit)
        return items, total

    async def set_employee_status(self, tenant_id: ObjectId, membership_id: ObjectId,
                                  previous: str, target: str) -> dict | None:
        return await self.memberships.find_one_and_update(
            {"_id": membership_id, "tenant_id": tenant_id, "role": "recruiter", "status": previous},
            {"$set": {"status": target, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )

    async def user(self, user_id: ObjectId) -> dict | None:
        return await self.users.find_one({"_id": user_id}, projection={
            "_id": 1, "full_name": 1, "email": 1, "is_active": 1,
        })
