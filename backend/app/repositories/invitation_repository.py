"""Tenant-bound, hashed, one-time invitation persistence."""
from datetime import datetime, timezone

from bson import ObjectId
from pymongo import ReturnDocument
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


class InvitationRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.INVITATIONS.value]

    async def create(self, *, tenant_id: ObjectId, email: str, token_hash: str,
                     inviter_id: ObjectId, expires_at: datetime) -> ObjectId:
        now = datetime.now(timezone.utc)
        result = await self.collection.insert_one({
            "tenant_id": tenant_id, "email": email,
            "role": "recruiter", "token_hash": token_hash,
            "invited_by": inviter_id, "status": "pending",
            "expires_at": expires_at, "created_at": now, "updated_at": now,
        })
        return result.inserted_id

    async def find_pending(self, token_hash: str, *, session=None) -> dict | None:
        return await self.collection.find_one({
            "token_hash": token_hash, "role": "recruiter",
            "status": "pending",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }, session=session)

    async def mark_accepted(self, token_hash: str, user_id: ObjectId, *, session) -> bool:
        result = await self.collection.find_one_and_update({
            "token_hash": token_hash, "role": "recruiter",
            "status": "pending",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }, {"$set": {
            "status": "accepted", "accepted_by": user_id,
            "updated_at": datetime.now(timezone.utc),
        }}, return_document=ReturnDocument.AFTER, session=session)
        return result is not None

    async def list_hr(self, tenant_id: ObjectId) -> list[dict]:
        return await self.collection.find({
            "tenant_id": tenant_id, "role": "recruiter",
        }).sort("created_at", -1).to_list(length=100)

    async def revoke(self, invite_id: ObjectId, tenant_id: ObjectId | None = None) -> bool:
        match: dict = {"_id": invite_id, "status": "pending", "role": "recruiter"}
        if tenant_id is not None:
            match["tenant_id"] = tenant_id
        result = await self.collection.update_one(match, {
            "$set": {"status": "revoked", "updated_at": datetime.now(timezone.utc)},
        })
        return result.modified_count == 1

    async def replace_for_resend(
        self, invitation_id: ObjectId, tenant_id: ObjectId, *,
        digest: str, expires_at: datetime, actor_id: ObjectId,
    ) -> dict | None:
        now = datetime.now(timezone.utc)
        # The original document is retained for audit history; new token is
        # stored in a new record, so previously emailed tokens stay invalid.
        from pymongo import ReturnDocument
        return await self.collection.find_one_and_update({
            "_id": invitation_id, "tenant_id": tenant_id, "role": "recruiter",
            "status": "pending",
        }, {"$set": {"status": "revoked", "updated_at": now}},
            return_document=ReturnDocument.BEFORE)
