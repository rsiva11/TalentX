"""Tenant-isolated interview records and atomic candidate/HR lifecycle transitions."""
from datetime import datetime, timedelta, timezone
 
from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName
from app.security.candidate_access import candidate_owner_id, candidate_resource_id

WINDOW_HOURS = 24


class InterviewRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.INTERVIEWS.value]
        self.applications = db[CollectionName.APPLICATIONS.value]
        self.users = db[CollectionName.USERS.value]

    async def application(self, tenant_id: ObjectId, application_id: ObjectId) -> dict | None:
        return await self.applications.find_one({
            "_id": application_id, "tenant_id": tenant_id,
        })

    async def create_pending(self, *, application: dict, recruiter_id: ObjectId,
                             meeting_url: str,
                             instructions: str) -> dict:
        now = datetime.now(timezone.utc)
        doc = {
            "tenant_id": application["tenant_id"], "application_id": application["_id"],
            "job_id": application["job_id"], "candidate_id": application["candidate_id"],
            "scheduled_by": recruiter_id,
            "meeting_url": meeting_url, "instructions": instructions,
            "status": "pending_delivery", "sent_at": None, "expires_at": None,
            "created_at": now, "updated_at": now,
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def activate(self, interview_id: ObjectId, sent_at: datetime) -> dict | None:
        return await self.collection.find_one_and_update(
            {"_id": interview_id, "status": "pending_delivery"},
            {"$set": {
                "status": "invited", "sent_at": sent_at,
                "expires_at": sent_at + timedelta(hours=WINDOW_HOURS),
                "updated_at": sent_at,
            }},
            return_document=ReturnDocument.AFTER,
        )

    async def mark_delivery_unknown(self, interview_id: ObjectId) -> None:
        await self.collection.update_one(
            {"_id": interview_id, "status": "pending_delivery"},
            {"$set": {"status": "delivery_unknown", "updated_at": datetime.now(timezone.utc)}},
        )

    async def remove_pending(self, interview_id: ObjectId) -> None:
        await self.collection.delete_one({"_id": interview_id, "status": "pending_delivery"})

    async def candidate_get(self, candidate_id: ObjectId,
                            interview_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "_id": candidate_resource_id(interview_id), "candidate_id": candidate_owner_id(candidate_id),
            "status": {"$nin": ["pending_delivery", "delivery_unknown"]},
        })

    async def candidate_list(self, candidate_id: ObjectId, limit: int,
                             offset: int) -> tuple[list[dict], int]:
        selector = {"candidate_id": candidate_owner_id(candidate_id), "status": {"$nin": ["pending_delivery", "delivery_unknown"]}}
        total = await self.collection.count_documents(selector)
        docs = await self.collection.find(selector).sort(
            [("sent_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return docs, total

    async def organization_get(self, tenant_id: ObjectId,
                               interview_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "_id": interview_id, "tenant_id": tenant_id,
            "status": {"$ne": "pending_delivery"},
        })

    async def organization_list(self, tenant_id: ObjectId, limit: int,
                                offset: int) -> tuple[list[dict], int]:
        selector = {"tenant_id": tenant_id}
        total = await self.collection.count_documents(selector)
        docs = await self.collection.find(selector).sort(
            [("sent_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return docs, total

    async def check_in(self, candidate_id: ObjectId, interview_id: ObjectId,
                       now: datetime) -> dict | None:
        return await self.collection.find_one_and_update(
            {"_id": candidate_resource_id(interview_id), "candidate_id": candidate_owner_id(candidate_id),
             "status": "invited", "sent_at": {"$lte": now},
             "expires_at": {"$gt": now}},
            {"$set": {"status": "checked_in", "checked_in_at": now, "updated_at": now}},
            return_document=ReturnDocument.AFTER,
        )

    async def complete(self, tenant_id: ObjectId, interview_id: ObjectId,
                       actor_id: ObjectId, feedback: dict, now: datetime) -> dict | None:
        return await self.collection.find_one_and_update(
            {"_id": interview_id, "tenant_id": tenant_id, "status": "checked_in"},
            {"$set": {
                "status": "completed", "completed_at": now, "updated_at": now,
                "feedback": {**feedback, "reviewed_by": actor_id, "reviewed_at": now},
            }},
            return_document=ReturnDocument.AFTER,
        )

    async def mark_missed(self, interview_id: ObjectId, now: datetime) -> dict | None:
        return await self.collection.find_one_and_update(
            {"_id": interview_id, "status": "invited", "expires_at": {"$lte": now}},
            {"$set": {"status": "missed", "updated_at": now}},
            return_document=ReturnDocument.AFTER,
        )
