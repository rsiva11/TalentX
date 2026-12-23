"""Admin-only read access to authentication audit history."""
from pymongo.asynchronous.database import AsyncDatabase 

from app.repositories.audit_repository import AuditRepository
from app.schemas.audit_schema import SecurityAuditItem
from app.security.authorization import require_platform_admin


class AuditService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.audit = AuditRepository(db)

    async def list_events(
        self, access_token: str, *, limit: int, offset: int,
    ) -> list[SecurityAuditItem]:
        await require_platform_admin(self.db, access_token)
        docs = await self.audit.latest(limit=limit, offset=offset)
        return [
            SecurityAuditItem(
                id=str(doc["_id"]), event=doc["event"],
                actor_id=str(doc["actor_id"]) if doc.get("actor_id") else None,
                target_id=str(doc["target_id"]) if doc.get("target_id") else None,
                tenant_id=str(doc["tenant_id"]) if doc.get("tenant_id") else None,
                occurred_at=doc["occurred_at"],
            ) for doc in docs
        ]
