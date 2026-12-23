"""Approved-organization profile persistence, scoped by organization ID."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument 
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


class CompanyRepository:
    def __init__(self, db: AsyncDatabase):
        self.organizations = db[CollectionName.ORGANIZATIONS.value]

    async def company(self, tenant_id: ObjectId) -> dict | None:
        return await self.organizations.find_one({"_id": tenant_id, "status": "approved"})

    async def update_company(self, tenant_id: ObjectId, changes: dict) -> dict | None:
        return await self.organizations.find_one_and_update(
            {"_id": tenant_id, "status": "approved"},
            {"$set": {**changes, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )
