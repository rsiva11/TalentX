"""Expiring one-time password resets with MongoDB atomic transactions.""" 
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from pymongo.asynchronous.database import AsyncDatabase
from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.exceptions import BadRequestException, RateLimitException
from app.database.collections import CollectionName
from app.security.password_manager import hash_password
from app.services.email_service import send_password_reset

RESET_TTL_MINUTES = 30
_REQUEST_RATE_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], 3600) end
return count
"""


class PasswordResetService:
    def __init__(self, db: AsyncDatabase, redis: Redis):
        self.db = db
        self.redis = redis
        self.settings = get_settings()
        self.users = db[CollectionName.USERS.value]
        self.resets = db[CollectionName.PASSWORD_RESETS.value]

    def _digest(self, value: str) -> str:
        return hmac.new(
            self.settings.jwt_secret_key.get_secret_value().encode(),
            value.encode(), hashlib.sha256,
        ).hexdigest()

    async def request(self, email: str) -> None:
        normalized = email.strip().lower()
        key = f"{self.settings.redis_key_prefix}:auth:password-reset-rate:{self._digest(normalized)}"
        attempts = int(await self.redis.eval(_REQUEST_RATE_SCRIPT, 1, key))
        if attempts > 3:
            raise RateLimitException("Too many password reset attempts")
        user = await self.users.find_one(
            {"email": normalized, "is_active": True},
            {"_id": 1, "email": 1},
        )
        if not user:
            return
        secret = secrets.token_urlsafe(32)
        now = datetime.now(timezone.utc)
        # Invalidate any previously requested unused reset links for this user.
        await self.resets.update_many(
            {"user_id": user["_id"], "status": "pending"},
            {"$set": {"status": "revoked", "updated_at": now}},
        )
        created = await self.resets.insert_one({
            "user_id": user["_id"], "token_digest": self._digest(secret),
            "status": "pending", "expires_at": now + timedelta(minutes=RESET_TTL_MINUTES),
            "created_at": now, "updated_at": now,
        })
        try:
            await send_password_reset(normalized, secret, expires_minutes=RESET_TTL_MINUTES)
        except BaseException:
            await self.resets.update_one(
                {"_id": created.inserted_id, "status": "pending"},
                {"$set": {"status": "revoked", "updated_at": datetime.now(timezone.utc)}},
            )
            raise

    async def confirm(self, token: str, password: str):
        token_digest = self._digest(token)
        hashed = hash_password(password)
        now = datetime.now(timezone.utc)
        async def apply(session):
            from pymongo import ReturnDocument
            record = await self.resets.find_one_and_update(
                {"token_digest": token_digest, "status": "pending",
                 "expires_at": {"$gt": datetime.now(timezone.utc)}},
                {"$set": {"status": "used", "used_at": now, "updated_at": now}},
                return_document=ReturnDocument.AFTER, session=session,
            )
            if record is None:
                raise BadRequestException("Invalid or expired password reset token")
            updated = await self.users.update_one(
                {"_id": record["user_id"], "is_active": True},
                {"$set": {"password_hash": hashed, "password_changed_at": now,
                          "updated_at": now}, "$inc": {"password_version": 1}}, session=session,
            )
            if updated.modified_count != 1:
                raise BadRequestException("Account is unavailable")
            # Invalidate all pending reset links for this account.
            await self.resets.update_many(
                {"user_id": record["user_id"], "status": "pending"},
                {"$set": {"status": "revoked", "updated_at": now}},
                session=session,
            )
            return record["user_id"]
        async with self.db.client.start_session() as session:
            return await session.with_transaction(apply)
