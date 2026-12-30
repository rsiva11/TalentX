"""MongoDB is the authoritative communication ledger; Redis carries IDs only."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError

from app.database.collections import CollectionName

MAX_ATTEMPTS = 4
LEASE_SECONDS = 180


def now():
    return datetime.now(timezone.utc)


def event_id(tenant, application, kind, resource, version):
    raw = f"{tenant}:{application}:{kind}:{resource}:{version}"
    return ObjectId(sha256(raw.encode()).hexdigest()[:24])


class RecruitmentEmailRepository:
    def __init__(self, db):
        self.db = db
        self.collection = db[CollectionName.RECRUITMENT_EMAILS.value]

    async def resource(self, collection, tenant, resource_id):
        return await self.db[collection].find_one({"_id": resource_id, "tenant_id": tenant})

    async def user(self, user_id):
        return await self.db[CollectionName.USERS.value].find_one({"_id": user_id})

    async def organization(self, tenant):
        return await self.db[CollectionName.ORGANIZATIONS.value].find_one(
            {"_id": tenant, "status": "approved"})

    async def member(self, tenant, actor, role):
        member = await self.db[CollectionName.MEMBERSHIPS.value].find_one(
            {"tenant_id": tenant, "user_id": actor, "role": role, "status": "active"})
        user = await self.user(actor)
        expected = {"recruiter": "hr", "organization_admin": "organization_admin"}[role]
        return bool(member and user and user.get("is_active") is True
                    and user.get("account_type") == expected and user.get("platform_role") is None)

    async def insert(self, doc):
        try:
            await self.collection.insert_one(doc)
        except DuplicateKeyError:
            existing = await self.get(doc["tenant_id"], doc["_id"])
            if not existing or existing["content_hash"] != doc["content_hash"]:
                raise
            return existing
        return doc

    async def get(self, tenant, email_id):
        return await self.collection.find_one({"tenant_id": tenant, "_id": email_id})

    async def history(self, tenant, limit, offset):
        return await self.collection.find({"tenant_id": tenant}).sort(
            [("created_at", -1), ("_id", -1)]).skip(offset).limit(limit).to_list(length=limit)

    async def transition(self, tenant, email_id, expected, target, **fields):
        return await self.collection.find_one_and_update(
            {"tenant_id": tenant, "_id": email_id, "status": expected},
            {"$set": {"status": target, "updated_at": now(), **fields}},
            return_document=ReturnDocument.AFTER)

    async def claim(self, tenant, email_id):
        return await self.collection.find_one_and_update(
            {"tenant_id": tenant, "_id": email_id, "status": "queued",
             "next_attempt_at": {"$lte": now()}, "attempts": {"$lt": MAX_ATTEMPTS}},
            {"$set": {"status": "sending", "lease": uuid4().hex,
                      "lease_until": now() + timedelta(seconds=LEASE_SECONDS), "updated_at": now()},
             "$inc": {"attempts": 1}}, return_document=ReturnDocument.AFTER)

    async def begin_submission(self, tenant, email_id, lease, *, expected_kind=None):
        selector = {"tenant_id": tenant, "_id": email_id, "status": "sending", "lease": lease,
                    "lease_until": {"$gt": now()}}
        if expected_kind is not None:
            selector["kind"] = expected_kind
        return await self.collection.find_one_and_update(
            selector,
            {"$set": {"status": "submitting", "updated_at": now()}},
            return_document=ReturnDocument.AFTER)

    async def finish(self, doc, outcome):
        attempts = doc["attempts"]
        if outcome == "retryable":
            outcome = "queued" if attempts < MAX_ATTEMPTS else "failed"
        if outcome not in {"accepted", "queued", "failed", "unknown"}:
            outcome = "unknown"
        fields = {"status": outcome, "updated_at": now(), "last_outcome": outcome}
        if outcome == "queued":
            fields["next_attempt_at"] = now() + timedelta(seconds=min(900, 30 * 2 ** (attempts - 1)))
        if outcome == "accepted":
            fields["accepted_at"] = now()
        return await self.collection.update_one(
            {"tenant_id": doc["tenant_id"], "_id": doc["_id"], "lease": doc["lease"],
             "status": {"$in": ["sending", "submitting"]}},
            {"$set": fields, "$unset": {"lease": "", "lease_until": ""}})

    async def recover_and_due(self, limit=100):
        # No automatic replay after a crash during an uncertain submission.
        await self.collection.update_many(
            {"status": {"$in": ["sending", "submitting"]}, "lease_until": {"$lte": now()}},
            {"$set": {"status": "unknown", "updated_at": now(), "last_outcome": "unknown"},
             "$unset": {"lease": "", "lease_until": ""}})
        return await self.collection.find(
            {"status": "queued", "next_attempt_at": {"$lte": now()}, "attempts": {"$lt": MAX_ATTEMPTS}},
            {"_id": 1, "tenant_id": 1}).sort("next_attempt_at", 1).limit(limit).to_list(length=limit)
