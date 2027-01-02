"""Tenant-scoped catalogue stored atomically on the organization document."""
from bson import ObjectId
from pymongo import ReturnDocument

class DepartmentRepository:
    def __init__(self, db):
        self.organizations = db["organizations"]

    async def list(self, tenant):
        row = await self.organizations.find_one({"_id": tenant, "status": "approved"}, projection={"departments": 1})
        return (row or {}).get("departments", [])

    async def create(self, tenant, body):
        key = body.name.casefold()
        item = {"id": ObjectId(), "name": body.name, "key": key, "description": body.description, "status": "active"}
        row = await self.organizations.find_one_and_update(
            {"_id": tenant, "status": "approved", "departments.key": {"$ne": key},
             "departments.199": {"$exists": False}},
            {"$push": {"departments": item}}, return_document=ReturnDocument.AFTER,
            projection={"_id": 1})
        return item if row is not None else None

    async def update(self, tenant, department, body):
        key = body.name.casefold()
        row = await self.organizations.find_one_and_update(
            {"_id": tenant, "status": "approved", "departments.id": department,
             "departments": {"$not": {"$elemMatch": {"id": {"$ne": department}, "key": key}}}},
            {"$set": {"departments.$[d].name": body.name, "departments.$[d].key": key,
                      "departments.$[d].description": body.description, "departments.$[d].status": body.status}},
            array_filters=[{"d.id": department}], return_document=ReturnDocument.AFTER,
            projection={"departments": 1})
        return next((d for d in row["departments"] if d["id"] == department), None) if row else None
