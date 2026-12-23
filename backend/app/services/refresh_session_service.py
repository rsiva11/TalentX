"""Redis-backed refresh-token rotation and replay invalidation.
 
Only HMAC digests of refresh token IDs are stored; raw JWTs never enter Redis.
Access tokens are stateless and remain valid for their short configured TTL.
"""
import hashlib
import hmac
import json
from uuid import uuid4

from bson import ObjectId
from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException
from app.security.jwt_manager import (
    decode_refresh_token, decode_refresh_password_version, issue_access_token, issue_refresh_token,
)

# Compare and rotate atomically to prevent simultaneous refresh requests
# from both succeeding. A stale, previously used token revokes this session.
_ROTATE = """
local raw = redis.call('GET', KEYS[1])
if not raw then return 0 end
local data = cjson.decode(raw)
if data.user_id ~= ARGV[1] then return 0 end
if data.token_digest ~= ARGV[2] then
    redis.call('DEL', KEYS[1])
    return -1
end
data.token_digest = ARGV[3]
redis.call('SET', KEYS[1], cjson.encode(data), 'EX', tonumber(ARGV[4]))
return 1
"""

_REVOKE = """
local raw = redis.call('GET', KEYS[1])
if not raw then return 0 end
local data = cjson.decode(raw)
if data.user_id ~= ARGV[1] or data.token_digest ~= ARGV[2] then
    return 0
end
redis.call('DEL', KEYS[1])
return 1
"""


class RefreshSessionService:
    def __init__(self, redis: Redis):
        self.redis = redis
        self.settings = get_settings()

    def _key(self, sid: str) -> str:
        return f"{self.settings.redis_key_prefix}:auth:refresh-session:{sid}"

    def _digest(self, jti: str) -> str:
        return hmac.new(
            self.settings.jwt_secret_key.get_secret_value().encode("utf-8"),
            jti.encode("ascii"), hashlib.sha256,
        ).hexdigest()

    async def create(self, user_id: ObjectId, password_version: int = 0) -> tuple[str, str, int]:
        sid = uuid4().hex
        refresh, jti, ttl = issue_refresh_token(user_id, sid, password_version)
        # Collisions are cryptographically negligible; NX prevents overwrites.
        ok = await self.redis.set(
            self._key(sid),
            json.dumps({"user_id": str(user_id), "token_digest": self._digest(jti)}),
            ex=ttl, nx=True,
        )
        if not ok:
            raise RuntimeError("Could not create refresh session")
        access, access_ttl = issue_access_token(user_id, sid, password_version)
        return access, refresh, access_ttl

    async def rotate(self, token: str, *, active_user_id: ObjectId, password_version: int = 0) -> tuple[str, str, int]:
        user_id, sid, old_jti = decode_refresh_token(token)
        if user_id != active_user_id or decode_refresh_password_version(token) != password_version:
            raise UnauthorizedException("Refresh token revoked after password change")
        refresh, next_jti, ttl = issue_refresh_token(user_id, sid, password_version)
        result = await self.redis.eval(
            _ROTATE, 1, self._key(sid), str(user_id),
            self._digest(old_jti), self._digest(next_jti), ttl,
        )
        if int(result) != 1:
            raise UnauthorizedException("Refresh session expired, revoked, or reused")
        access, access_ttl = issue_access_token(user_id, sid, password_version)
        return access, refresh, access_ttl

    async def session_is_active(self, sid: str, user_id: ObjectId) -> bool:
        """Fail closed when Redis is unavailable or the session was revoked."""
        raw = await self.redis.get(self._key(sid))
        if raw is None:
            return False
        try:
            payload = json.loads(raw)
        except (ValueError, TypeError):
            return False
        return payload.get("user_id") == str(user_id)

    async def revoke_all(self, user_id: ObjectId) -> None:
        """Revoke every refresh/access session for one user.

        A bounded scan avoids Redis KEYS and only deletes matching session
        records after their user ID is verified.
        """
        pattern = f"{self.settings.redis_key_prefix}:auth:refresh-session:*"
        async for key in self.redis.scan_iter(match=pattern, count=100):
            raw = await self.redis.get(key)
            if raw is None:
                continue
            try:
                data = json.loads(raw)
            except (ValueError, TypeError):
                continue
            if data.get("user_id") == str(user_id):
                await self.redis.delete(key)

    async def revoke(self, token: str) -> None:
        user_id, sid, jti = decode_refresh_token(token)
        await self.redis.eval(
            _REVOKE, 1, self._key(sid), str(user_id), self._digest(jti),
        )
