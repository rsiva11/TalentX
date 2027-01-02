"""Authentication and defensive login throttling (no public registration).""" 
import hashlib
import hmac

from bson import ObjectId
from redis.asyncio import Redis
from pymongo.asynchronous.database import AsyncDatabase

from app.core.config import get_settings
from app.core.exceptions import RateLimitException, UnauthorizedException
from app.repositories.membership_repository import MembershipRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth_schema import AccessTokenResponse, CurrentUserResponse, MembershipInfo
from app.security.jwt_manager import decode_access_token, decode_refresh_token
from app.services.refresh_session_service import RefreshSessionService
from app.services.password_reset_service import PasswordResetService
from app.security.password_manager import verify_password
from app.security.rbac import OrganizationRole, PlatformRole, account_can_hold_organization_role
from app.database.collections import CollectionName
from app.repositories.audit_repository import AuditRepository, AuditEvent

_RATE_LIMIT_SCRIPT = """
local count = redis.call('INCR', KEYS[1])
if count == 1 then redis.call('EXPIRE', KEYS[1], ARGV[1]) end
return count
"""


class AuthService:
    def __init__(self, database: AsyncDatabase, redis: Redis):
        self.users = UserRepository(database)
        self.memberships = MembershipRepository(database)
        self.redis = redis
        self.refresh_sessions = RefreshSessionService(redis)
        self.password_resets = PasswordResetService(database, redis)
        self.audit = AuditRepository(database)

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
            await self.audit.record(AuditEvent.LOGIN_RATE_LIMITED, subject_digest=digest)
            raise RateLimitException("Too many login attempts; retry later")
        user = await self.users.by_email(normalized)
        if not user or not verify_password(password, user.get("password_hash", "")) or user.get("is_active") is not True:
            await self.audit.record(AuditEvent.LOGIN_FAILED, subject_digest=digest)
            raise UnauthorizedException("Invalid email or password")
        access, refresh, expires_in = await self.refresh_sessions.create(user["_id"], user.get("password_version", 0))
        await self.redis.delete(key)
        await self.audit.record(AuditEvent.LOGIN_SUCCEEDED, actor_id=user["_id"])
        return AccessTokenResponse(
            access_token=access, refresh_token=refresh, expires_in=expires_in,
            refresh_expires_in=settings.refresh_token_expire_days * 86400,
        )

    async def refresh(self, refresh_token: str) -> AccessTokenResponse:
        user_id, _, _ = decode_refresh_token(refresh_token)
        user = await self.users.by_id(user_id)
        if user is None or user.get("is_active") is not True:
            raise UnauthorizedException("Account unavailable")
        access, next_refresh, expires_in = await self.refresh_sessions.rotate(
            refresh_token, active_user_id=user_id,
            password_version=user.get("password_version", 0),
        )
        await self.audit.record(AuditEvent.TOKEN_REFRESHED, actor_id=user_id)
        return AccessTokenResponse(
            access_token=access, refresh_token=next_refresh, expires_in=expires_in,
            refresh_expires_in=get_settings().refresh_token_expire_days * 86400,
        )

    async def logout(self, refresh_token: str) -> None:
        user_id, _, _ = decode_refresh_token(refresh_token)
        await self.refresh_sessions.revoke(refresh_token)
        await self.audit.record(AuditEvent.SESSION_REVOKED, actor_id=user_id)

    async def request_password_reset(self, email: str) -> None:
        await self.password_resets.request(email)
        await self.audit.record(
            AuditEvent.PASSWORD_RESET_REQUESTED,
            subject_digest=hmac.new(
                get_settings().jwt_secret_key.get_secret_value().encode("utf-8"),
                email.strip().lower().encode("utf-8"), hashlib.sha256,
            ).hexdigest(),
        )

    async def reset_password(self, token: str, password: str) -> None:
        user_id = await self.password_resets.confirm(token, password)
        await self.refresh_sessions.revoke_all(user_id)
        await self.audit.record(AuditEvent.PASSWORD_RESET_COMPLETED, actor_id=user_id)

    async def current_user(self, access_token: str) -> CurrentUserResponse:
        user_id = decode_access_token(access_token)
        user = await self.users.by_id(user_id)
        if user is None or user.get("is_active") is not True:
            raise UnauthorizedException("Account unavailable")
        platform_role = user.get("platform_role")
        if platform_role is not None and platform_role not in {PlatformRole.PLATFORM_ADMIN.value, PlatformRole.SUPPORTER.value}:
            raise UnauthorizedException("Account role is invalid")
        records = await self.memberships.active_memberships(user_id)
        memberships: list[MembershipInfo] = []
        for record in records:
            if not isinstance(record.get("tenant_id"), ObjectId):
                continue
            try:
                role = OrganizationRole(record["role"])
            except (ValueError, TypeError, KeyError):
                continue
            if not account_can_hold_organization_role(user.get("account_type"), role):
                continue
            approved = await self.users.collection.database[CollectionName.ORGANIZATIONS.value].find_one(
                {"_id": record["tenant_id"], "status": "approved"},
                projection={"_id": 1},
            )
            if approved is None:
                continue
            memberships.append(MembershipInfo(tenant_id=str(record["tenant_id"]), role=role.value))
        return CurrentUserResponse(
            id=str(user["_id"]), email=user["email"],
            role=platform_role, memberships=memberships,
            account_type=user.get("account_type"),
            email_verified=user.get("email_verified") is True,
        )
