"""Private, finite MongoDB sessions with atomic turn advancement."""
from datetime import datetime, timezone
from pymongo import ReturnDocument
from app.database.collections import CollectionName
from app.security.candidate_access import candidate_owner_id, candidate_resource_id

class MockInterviewRepository:
    def __init__(self, db):
        self.collection = db[CollectionName.MOCK_INTERVIEWS.value]

    async def create(self, candidate_id, job, questions: list[str]) -> dict:
        now = datetime.now(timezone.utc)
        doc = {
            "candidate_id": candidate_owner_id(candidate_id), "job_id": job["_id"],
            "job_title": job["title"], "questions": questions,
            "turns": [], "current_index": 0, "status": "active",
            "created_at": now, "updated_at": now,
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def get(self, candidate_id, session_id):
        return await self.collection.find_one({
            "_id": candidate_resource_id(session_id), "candidate_id": candidate_owner_id(candidate_id),
        })

    async def advance(self, candidate_id, session_id, current_index: int,
                      answer: str, question: str, total: int):
        now = datetime.now(timezone.utc)
        finished = current_index + 1 == total
        return await self.collection.find_one_and_update(
            {"_id": candidate_resource_id(session_id), "candidate_id": candidate_owner_id(candidate_id),
             "current_index": current_index, "status": "active",
             f"questions.{current_index}": question},
            {"$push": {"turns": {"number": current_index,
                                   "question": question, "answer": answer}},
             "$set": {"current_index": current_index + 1,
                       "status": "completed" if finished else "active",
                       "updated_at": now}},
            return_document=ReturnDocument.AFTER,
        )

    async def delete(self, candidate_id, session_id) -> bool:
        result = await self.collection.delete_one({
            "_id": candidate_resource_id(session_id), "candidate_id": candidate_owner_id(candidate_id),
        })
        return result.deleted_count == 1
