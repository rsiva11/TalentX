"""One hiring recommendation per application, tenant-scoped approval decisions."""
from datetime import datetime, timezone

from bson import ObjectId 
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


class HiringRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.HIRING.value]
        self.applications = db[CollectionName.APPLICATIONS.value]
        self.interviews = db[CollectionName.INTERVIEWS.value]

    async def application(self, tenant_id: ObjectId, application_id: ObjectId) -> dict | None:
        return await self.applications.find_one({
            "_id": application_id, "tenant_id": tenant_id,
        })

    async def completed_interview(self, tenant_id: ObjectId, application_id: ObjectId) -> dict | None:
        return await self.interviews.find_one({
            "tenant_id": tenant_id, "application_id": application_id,
            "status": "completed",
            "feedback.recommendation": "proceed",
        })

    async def interview(self, tenant_id, interview_id):
        return await self.interviews.find_one({"_id": interview_id, "tenant_id": tenant_id})

    async def recommend(self, application: dict, interview: dict,
                        reviewer_id: ObjectId, justification: str) -> dict:
        now = datetime.now(timezone.utc)
        record = {
            "tenant_id": application["tenant_id"],
            "application_id": application["_id"], "job_id": application["job_id"],
            "candidate_id": application["candidate_id"], "interview_id": interview["_id"],
            "status": "pending_approval", "recommended_by": reviewer_id,
            "justification": justification, "recommended_at": now,
            "decided_by": None, "decided_at": None, "decision_reason": None,
            "created_at": now, "updated_at": now,
        }
        result = await self.collection.insert_one(record)
        record["_id"] = result.inserted_id
        return record

    async def get(self, tenant_id: ObjectId, hiring_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "_id": hiring_id, "tenant_id": tenant_id,
        })

    async def list(self, tenant_id: ObjectId, status: str | None,
                   limit: int, offset: int) -> tuple[list[dict], int]:
        query: dict = {"tenant_id": tenant_id}
        if status is not None:
            query["status"] = status
        total = await self.collection.count_documents(query)
        items = await self.collection.find(query).sort(
            [("recommended_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return items, total

    async def decide(self, tenant_id: ObjectId, hiring_id: ObjectId,
                     admin_id: ObjectId, decision: str,
                     reason: str, *, expected: dict) -> dict | None:
        if decision not in {"approved", "declined"}:
            raise ValueError("Invalid final decision")
        now = datetime.now(timezone.utc)
        return await self.collection.find_one_and_update(
            {"_id": hiring_id, "tenant_id": tenant_id, "status": "pending_approval",
             "recommended_by": {"$eq": expected["recommended_by"], "$ne": admin_id},
             "application_id": expected["application_id"], "candidate_id": expected["candidate_id"],
             "job_id": expected["job_id"], "interview_id": expected["interview_id"],
             "justification": expected["justification"]},
            {"$set": {
                "status": decision, "decided_by": admin_id, "decided_at": now,
                "decision_reason": reason, "updated_at": now,
            }},
            return_document=ReturnDocument.AFTER,
        )

    async def candidate_decision(self, candidate_id: ObjectId,
                                 application_id: ObjectId) -> dict | None:
        return await self.collection.find_one({
            "candidate_id": candidate_id, "application_id": application_id,
            "status": {"$in": ["approved", "declined"]},
        })
