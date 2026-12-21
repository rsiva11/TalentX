"""Authentication and defensive login throttling (no public registration)."""
import hashlib
import hmac

from bson import ObjectId
from redis.asyncio import Redis
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.exceptions import RateLimitException, UnauthorizedException
from app.repositories.user_repository import UserRepository
from app.schemas.auth_schema import AccessTokenResponse, CurrentUserResponse
from app.security.jwt_manager import decode_access_token, issue_access_token
from app.security.password_manager import verify_password

# INCR + EXPIRE is atomic; Redis failure prevents login rather than bypassing limits.
_RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return count
"""


class AuthService:
    def __init__(self, database: AsyncDatabase, redis: Redis):
        self.users = UserRepository(database)
        self.redis = redis

    async def login(self, email: str, password: str) -> AccessTokenResponse:
        settings = get_settings()
        normalized = email.strip().lower()
        digest = hmac.new(
            settings.jwt_secret_key.get_secret_value().encode("utf-8"),
            normalized.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        key = f"{settings.redis_key_prefix}:auth:login:{digest}"
        attempts = int(await self.redis.eval(
            _RATE_LIMIT_SCRIPT, 1, key, settings.account_lockout_minutes * 60,
        ))
        if attempts > settings.max_login_attempts:
            raise RateLimitException("Too many login attempts; retry later")
        user = await self.users.by_email(normalized)
        if not user or not verify_password(password, user.get("password_hash", "")) or user.get("is_active") is not True:
            raise UnauthorizedException("Invalid email or password")
        # Retain the rate limit after success to block credential stuffing.
        token, expires_in = issue_access_token(user["_id"])
        return AccessTokenResponse(access_token=token, expires_in=expires_in)

    async def current_user(self, access_token: str) -> CurrentUserResponse:
        user_id = decode_access_token(access_token)
        user = await self.users.by_id(user_id)
        if user is None or user.get("is_active") is not True:
            raise UnauthorizedException("Account unavailable")
        tenant_id = user.get("tenant_id")
        if tenant_id is not None and not isinstance(tenant_id, ObjectId):
            raise UnauthorizedException("Account context unavailable")
        return CurrentUserResponse(
            id=str(user["_id"]), email=user["email"],
            tenant_id=str(tenant_id) if tenant_id is not None else None,
            role=user.get("role"),
        )
