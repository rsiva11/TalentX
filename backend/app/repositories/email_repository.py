"""MongoDB durable outbox; Redis messages are only delivery hints."""
from datetime import datetime, timedelta, timezone
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.models.email_model import EmailState


def now():
    return datetime.now(timezone.utc)


class EmailRepository:
    def __init__(self, db):
        self.records = db["email_deliveries"]
        self.offers = db["approved_offer_letters"]

    async def ensure_indexes(self):
        await self.records.create_index([("status", 1), ("next_attempt_at", 1)])
        await self.records.create_index([("tenant_id", 1), ("created_at", -1)])

    async def enqueue(self, doc):
        try:
            await self.records.insert_one(doc)
        except DuplicateKeyError:
            pass
        return await self.records.find_one({"_id": doc["_id"], "tenant_id": doc["tenant_id"]})

    async def approve_offer(self, doc):
        try:
            await self.offers.insert_one(doc)
        except DuplicateKeyError:
            pass
        return await self.offers.find_one({"_id": doc["_id"], "tenant_id": doc["tenant_id"]})

    async def due(self, limit=20):
        return await self.records.find({
            "status": {"$in": [EmailState.QUEUED.value, EmailState.RETRY.value]},
            "next_attempt_at": {"$lte": now()},
        }, {"_id": 1}).sort("next_attempt_at", 1).limit(limit).to_list(length=limit)

    async def claim(self, delivery_id):
        current = now()
        return await self.records.find_one_and_update({
            "_id": delivery_id,
            "status": {"$in": ["queued", "retry"]},
            "next_attempt_at": {"$lte": current},
        }, {"$set": {"status": "sending", "updated_at": current},
            "$inc": {"attempts": 1}}, return_document=ReturnDocument.AFTER)

    async def finish(self, doc, status, code):
        current = now()
        if status == "retry" and doc["attempts"] >= 4:
            status = "failed"
        fields = {"status": status, "last_code": code, "updated_at": current}
        if status == "retry":
            fields["next_attempt_at"] = current + timedelta(seconds=30 * 2 ** (doc["attempts"] - 1))
        if status == "accepted":
            fields["accepted_at"] = current
        await self.records.update_one({
            "_id": doc["_id"], "status": "sending", "attempts": doc["attempts"],
        }, {"$set": fields})
        return status

    async def reconcile(self):
        # A lost process may have submitted SMTP DATA. Never replay uncertain sends.
        await self.records.update_many({
            "status": "sending", "updated_at": {"$lte": now() - timedelta(minutes=10)},
        }, {"$set": {"status": "unknown", "last_code": "WORKER_LOST", "updated_at": now()}})

    async def history(self, tenant_id, limit, offset):
        return await self.records.find({"tenant_id": tenant_id}).sort(
            [("created_at", -1), ("_id", -1)]
        ).skip(offset).limit(limit).to_list(length=limit)
