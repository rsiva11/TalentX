"""Resolve tenant access from approved organizations and active DB memberships.""" 
from dataclasses import dataclass

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.database.collections import CollectionName
from app.repositories.membership_repository import MembershipRepository
from app.repositories.user_repository import UserRepository
from app.security.jwt_manager import decode_access_token
from app.security.rbac import (
    OrganizationRole, Permission, account_can_hold_organization_role, require_permission,
)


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
    if user.get("platform_role") is not None:
        raise ForbiddenException()
    org = await database[CollectionName.ORGANIZATIONS.value].find_one(
        {"_id": tenant_id, "status": "approved"}, projection={"_id": 1},
    )
    if org is None:
        raise ForbiddenException()
    membership = await MembershipRepository(database).active_membership(user_id, tenant_id)
    if membership is None:
        raise ForbiddenException()
    try:
        role = OrganizationRole(membership["role"])
    except (ValueError, TypeError, KeyError):
        raise ForbiddenException() from None
    if not account_can_hold_organization_role(user.get("account_type"), role):
        raise ForbiddenException()
    if permission is not None:
        require_permission(role, permission)
    return TenantContext(user_id=user_id, tenant_id=tenant_id, role=role)
