"""Write-only security audit events and explicitly bounded admin reads.

Never persist passwords, JWTs, reset tokens or raw login email addresses.
"""
from datetime import datetime, timezone
from enum import StrEnum

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName


class AuditEvent(StrEnum):
    LOGIN_SUCCEEDED = "auth.login.succeeded"
    LOGIN_FAILED = "auth.login.failed"
    LOGIN_RATE_LIMITED = "auth.login.rate_limited"
    TOKEN_REFRESHED = "auth.token.refreshed"
    SESSION_REVOKED = "auth.session.revoked"
    PASSWORD_RESET_REQUESTED = "auth.password_reset.requested"
    PASSWORD_RESET_COMPLETED = "auth.password_reset.completed"


class AuditRepository:
    def __init__(self, db: AsyncDatabase):
        self.collection = db[CollectionName.AUDIT_LOGS.value]

    async def record(
        self, event: AuditEvent, *, actor_id: ObjectId | None = None,
        subject_digest: str | None = None,
    ) -> None:
        # Whitelisted schema: no caller-controlled metadata/secret fields.
        await self.collection.insert_one({
            "event": event.value,
            "actor_id": actor_id,
            "subject_digest": subject_digest,
            "occurred_at": datetime.now(timezone.utc),
        })

    async def latest(self, *, limit: int = 50, offset: int = 0) -> list[dict]:
        if not 1 <= limit <= 100 or not 0 <= offset <= 10000:
            raise ValueError("Invalid audit page")
        cursor = self.collection.find(
            {}, projection={"event": 1, "actor_id": 1, "occurred_at": 1},
        ).sort([("occurred_at", -1), ("_id", -1)]).skip(offset).limit(limit)
        return await cursor.to_list(length=limit)
