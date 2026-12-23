"""Platform RBAC with compatibility for the original protected bootstrap admin.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.repositories.user_repository import UserRepository
from app.security.jwt_manager import decode_access_token
from app.security.rbac import PlatformRole, Permission, require_platform_permission


async def verified_platform_actor(database: AsyncDatabase, access_token: str) -> tuple[ObjectId, PlatformRole]:
    user_id = decode_access_token(access_token)
    user = await UserRepository(database).by_id(user_id)
    if user is None or user.get("is_active") is not True:
        raise UnauthorizedException()
    try:
        role = PlatformRole(user.get("platform_role"))
    except (TypeError, ValueError):
        raise ForbiddenException() from None
    expected = {
        PlatformRole.PLATFORM_ADMIN: "platform_admin",
        PlatformRole.SUPPORTER: "supporter",
    }[role]
    if user.get("account_type") != expected:
        # The original one-time admin bootstrap predates account_type. Accept
        # only the admin id recorded by its immutable bootstrap claim.
        if role != PlatformRole.PLATFORM_ADMIN or user.get("account_type") is not None:
            raise ForbiddenException()
        bootstrap = await database["platform_bootstrap"].find_one({
            "_id": "first_platform_admin", "user_id": user_id,
        }, projection={"_id": 1})
        if bootstrap is None:
            raise ForbiddenException()
    return user_id, role


async def require_platform_permission_for_user(
    database: AsyncDatabase, access_token: str, permission: Permission,
) -> ObjectId:
    user_id, role = await verified_platform_actor(database, access_token)
    require_platform_permission(role, permission)
    return user_id


async def require_platform_role(
    database: AsyncDatabase, access_token: str, *allowed_roles: PlatformRole,
) -> ObjectId:
    if not allowed_roles:
        raise ForbiddenException()
    user_id, role = await verified_platform_actor(database, access_token)
    if role not in allowed_roles:
        raise ForbiddenException()
    return user_id


async def require_platform_admin(database: AsyncDatabase, access_token: str) -> ObjectId:
    return await require_platform_permission_for_user(
        database, access_token, Permission.PLATFORM_MANAGE,
    )
