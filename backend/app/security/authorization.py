"""Verified platform-role access gates."""
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.repositories.user_repository import UserRepository
from app.security.jwt_manager import decode_access_token
from app.security.rbac import PlatformRole


async def require_platform_role(
    database: AsyncDatabase, access_token: str, *allowed_roles: PlatformRole,
) -> ObjectId:
    user_id = decode_access_token(access_token)
    user = await UserRepository(database).by_id(user_id)
    if user is None or user.get("is_active") is not True:
        raise UnauthorizedException()
    if user.get("platform_role") not in {role.value for role in allowed_roles}:
        raise ForbiddenException()
    return user_id


async def require_platform_admin(database: AsyncDatabase, access_token: str) -> ObjectId:
    return await require_platform_role(database, access_token, PlatformRole.PLATFORM_ADMIN)
