"""Verified platform-role and organization access gates."""
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.repositories.user_repository import UserRepository
from app.security.jwt_manager import decode_access_token
from app.security.rbac import PlatformRole


async def require_platform_admin(database: AsyncDatabase, access_token: str) -> ObjectId:
    user_id = decode_access_token(access_token)
    user = await UserRepository(database).by_id(user_id)
    if user is None or user.get("is_active") is not True:
        raise UnauthorizedException()
    if user.get("platform_role") != PlatformRole.PLATFORM_ADMIN.value:
        raise ForbiddenException()
    return user_id
