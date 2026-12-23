"""Redis-backed single-use OTP with HMAC digest and atomic verification.""" 
import hashlib
import hmac
import json
import secrets
from typing import Any

from redis.asyncio import Redis

from app.core.config import get_settings
from app.core.exceptions import BadRequestException, RateLimitException

# Consume OTP atomically. The payload never contains the plaintext OTP.
_VERIFY_SCRIPT = """
local raw = redis.call('GET', KEYS[1])
if not raw then return nil end
local data = cjson.decode(raw)
if data.otp_digest == ARGV[1] then
    redis.call('DEL', KEYS[1])
    return raw
end
local attempts = redis.call('INCR', KEYS[2])
if attempts == 1 then redis.call('EXPIRE', KEYS[2], ARGV[2]) end
if attempts >= tonumber(ARGV[3]) then
    redis.call('DEL', KEYS[1])
end
return ''
"""

# Hourly request limit and short cooldown, no secret values in keys.
_REQUEST_SCRIPT = """
local n = redis.call('INCR', KEYS[1])
if n == 1 then redis.call('EXPIRE', KEYS[1], 3600) end
if n > 5 then return 0 end
if redis.call('SET', KEYS[2], '1', 'EX', 60, 'NX') == false then
    return 0
end
return 1
"""


class OTPService:
    def __init__(self, redis: Redis):
        self.redis = redis
        self.settings = get_settings()

    def _email_hash(self, email: str) -> str:
        return hmac.new(
            self.settings.jwt_secret_key.get_secret_value().encode(),
            email.encode(), hashlib.sha256,
        ).hexdigest()

    def _key(self, email: str) -> str:
        return f"{self.settings.redis_key_prefix}:candidate:otp:{self._email_hash(email)}"

    def _digest(self, email: str, code: str) -> str:
        return hmac.new(
            self.settings.jwt_secret_key.get_secret_value().encode(),
            (email + ":" + code).encode(), hashlib.sha256,
        ).hexdigest()

    async def issue(self, email: str, *, password_hash: str, full_name: str) -> str:
        digest = self._email_hash(email)
        prefix = self.settings.redis_key_prefix + ":candidate:"
        approved = await self.redis.eval(
            _REQUEST_SCRIPT, 2, prefix + "rate:" + digest, prefix + "cooldown:" + digest,
        )
        if int(approved) != 1:
            raise RateLimitException("Verification requests are temporarily limited")
        code = "".join(str(secrets.randbelow(10)) for _ in range(self.settings.otp_length))
        payload = json.dumps({
            "email": email,
            "password_hash": password_hash,
            "full_name": full_name,
            "otp_digest": self._digest(email, code),
        })
        await self.redis.set(self._key(email), payload, ex=self.settings.otp_expire_minutes * 60)
        return code

    async def invalidate(self, email: str) -> None:
        await self.redis.delete(self._key(email))

    async def verify(self, email: str, code: str) -> dict[str, Any]:
        # The Lua script handles verification, attempt limits and deletion together.
        digest = self._email_hash(email)
        raw = await self.redis.eval(
            _VERIFY_SCRIPT, 2, self._key(email),
            f"{self.settings.redis_key_prefix}:candidate:attempts:{digest}",
            self._digest(email, code),
            self.settings.otp_expire_minutes * 60,
            self.settings.otp_max_attempts,
        )
        if not raw:
            raise BadRequestException("Invalid or expired verification code")
        data = json.loads(raw)
        if data.get("email") != email:
            raise BadRequestException("Invalid or expired verification code")
        return data
