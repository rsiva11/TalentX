"""Verified tenant membership resolution for protected application services."""
from dataclasses import dataclass

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.repositories.membership_repository import MembershipRepository
from app.security.jwt_manager import decode_access_token
from app.security.rbac import OrganizationRole, Permission, require_permission
from app.repositories.user_repository import UserRepository


@dataclass(frozen=True, slots=True)
class TenantContext:
    user_id: ObjectId
    tenant_id: ObjectId
    role: OrganizationRole


async def resolve_tenant_context(
    database: AsyncDatabase, access_token: str, tenant_id: ObjectId,
    *, permission: Permission | None = None,
) -> TenantContext:
    if not isinstance(tenant_id, ObjectId):
        raise ForbiddenException()
    user_id = decode_access_token(access_token)
    user = await UserRepository(database).by_id(user_id)
    if user is None or user.get("is_active") is not True:
        raise UnauthorizedException()
    membership = await MembershipRepository(database).active_membership(user_id, tenant_id)
    if membership is None:
        raise ForbiddenException()
    try:
        role = OrganizationRole(membership["role"])
    except (ValueError, KeyError, TypeError):
        raise ForbiddenException() from None
    if permission is not None:
        require_permission(role, permission)
    return TenantContext(user_id=user_id, tenant_id=tenant_id, role=role)
