"""Tenant-bound assessment publishing and immutable candidate answer submissions."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument 
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName
from app.security.candidate_access import candidate_owner_id, candidate_resource_id


class AssessmentRepository:
    def __init__(self, db: AsyncDatabase):
        self.assessments = db[CollectionName.ASSESSMENTS.value]
        self.attempts = db[CollectionName.EVALUATIONS.value]
        self.jobs = db[CollectionName.JOBS.value]
        self.applications = db[CollectionName.APPLICATIONS.value]
        self.organizations = db[CollectionName.ORGANIZATIONS.value]

    async def job(self, tenant_id: ObjectId, job_id: ObjectId) -> dict | None:
        return await self.jobs.find_one({"_id": job_id, "tenant_id": tenant_id})

    async def create(self, tenant_id: ObjectId, actor_id: ObjectId, fields: dict) -> dict:
        now = datetime.now(timezone.utc)
        doc = {
            **fields, "tenant_id": tenant_id, "created_by": actor_id,
            "status": "draft", "created_at": now, "updated_at": now,
        }
        result = await self.assessments.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def get(self, tenant_id: ObjectId, assessment_id: ObjectId) -> dict | None:
        return await self.assessments.find_one({"_id": assessment_id, "tenant_id": tenant_id})

    async def list_for_job(self, tenant_id: ObjectId, job_id: ObjectId) -> list[dict]:
        return await self.assessments.find({
            "tenant_id": tenant_id, "job_id": job_id,
        }).sort("created_at", -1).limit(100).to_list(length=100)

    async def transition(self, tenant_id: ObjectId, assessment_id: ObjectId,
                         old: str, new: str) -> dict | None:
        return await self.assessments.find_one_and_update(
            {"_id": assessment_id, "tenant_id": tenant_id, "status": old},
            {"$set": {"status": new, "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )

    async def application(self, candidate_id: ObjectId, application_id: ObjectId) -> dict | None:
        return await self.applications.find_one({
            "_id": candidate_resource_id(application_id), "candidate_id": candidate_owner_id(candidate_id),
        })

    async def approved(self, tenant_id: ObjectId) -> bool:
        return await self.organizations.find_one({
            "_id": tenant_id, "status": "approved",
        }, {"_id": 1}) is not None

    async def submit(self, doc: dict) -> dict:
        now = datetime.now(timezone.utc)
        doc = {**doc, "submitted_at": now, "created_at": now, "updated_at": now}
        result = await self.attempts.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def candidate_attempt(self, candidate_id: ObjectId, application_id: ObjectId,
                                assessment_id: ObjectId) -> dict | None:
        return await self.attempts.find_one({
            "candidate_id": candidate_owner_id(candidate_id), "application_id": candidate_resource_id(application_id),
            "assessment_id": candidate_resource_id(assessment_id),
        })

    async def list_attempts(self, tenant_id: ObjectId, assessment_id: ObjectId,
                            limit: int, offset: int) -> tuple[list[dict], int]:
        query = {"tenant_id": tenant_id, "assessment_id": assessment_id}
        total = await self.attempts.count_documents(query)
        docs = await self.attempts.find(query).sort(
            [("submitted_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
        return docs, total

    async def review_ai_draft(self, tenant_id: ObjectId, assessment_id: ObjectId,
                              questions: list[dict]) -> dict | None:
        """Atomic draft-only answer-key replacement and explicit review marker."""
        return await self.assessments.find_one_and_update(
            {"_id": assessment_id, "tenant_id": tenant_id, "status": "draft",
             "ai_generated": True},
            {"$set": {"questions": questions, "answer_key_reviewed": True,
                      "updated_at": datetime.now(timezone.utc)}},
            return_document=ReturnDocument.AFTER,
        )
