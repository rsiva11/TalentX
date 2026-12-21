"""Tenant-bound, one-time HR invitation records."""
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
            "token_hash": token_hash, "status": "pending",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }, session=session)

    async def mark_accepted(self, token_hash: str, user_id: ObjectId, *, session) -> bool:
        result = await self.collection.find_one_and_update({
            "token_hash": token_hash, "status": "pending",
            "expires_at": {"$gt": datetime.now(timezone.utc)},
        }, {"$set": {
            "status": "accepted", "accepted_by": user_id,
            "updated_at": datetime.now(timezone.utc),
        }}, return_document=ReturnDocument.AFTER, session=session)
        return result is not None

    async def revoke(self, invite_id: ObjectId) -> None:
        await self.collection.update_one(
            {"_id": invite_id, "status": "pending"},
            {"$set": {"status": "revoked", "updated_at": datetime.now(timezone.utc)}},
        )
