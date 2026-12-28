"""MongoDB is source of truth; vector hits must resolve to live ready records."""
from datetime import datetime, timezone
from bson import ObjectId
from app.database.collections import CollectionName

class KnowledgeRepository:
    def __init__(self, db):
        self.collection = db[CollectionName.KNOWLEDGE.value]

    async def create_pending(self, actor_id, title: str, content: str, passages: list[str]):
        now = datetime.now(timezone.utc)
        doc = {
            "kind": "platform_kb", "title": title, "content": content,
            "passages": passages, "status": "pending",
            "created_by": actor_id, "created_at": now, "updated_at": now,
        }
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return doc

    async def activate(self, doc_id):
        return await self.collection.update_one(
            {"_id": doc_id, "kind": "platform_kb", "status": "pending"},
            {"$set": {"status": "ready", "updated_at": datetime.now(timezone.utc)}},
        )

    async def get(self, doc_id):
        return await self.collection.find_one({"_id": doc_id, "kind": "platform_kb"})

    async def ready_many(self, ids: list):
        if not ids:
            return []
        return await self.collection.find({
            "_id": {"$in": ids}, "kind": "platform_kb", "status": "ready",
        }).to_list(length=len(ids))

    async def deactivate(self, doc_id):
        return await self.collection.find_one_and_update(
            {"_id": doc_id, "kind": "platform_kb", "status": {"$ne": "deleted"}},
            {"$set": {"status": "deleted", "content": "", "passages": [],
                      "updated_at": datetime.now(timezone.utc)}},
        )
