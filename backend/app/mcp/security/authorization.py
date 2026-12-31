"""Live permission check for metadata reads before accessing email records."""
from bson import ObjectId

from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.repositories.user_repository import UserRepository
from app.security.jwt_manager import decode_access_claims
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context
from app.services.refresh_session_service import RefreshSessionService


async def authorize_metadata_read(db, redis, token, tenant_id):
    user_id, sid, version = decode_access_claims(token)
    actor = await resolve_tenant_context(db, token, ObjectId(tenant_id),
                                         permission=Permission.APPLICATIONS_REVIEW)
    if actor.user_id != user_id or actor.role not in {
        OrganizationRole.RECRUITER, OrganizationRole.ORGANIZATION_ADMIN,
    }:
        raise ForbiddenException()
    user = await UserRepository(db).by_id(user_id)
    if not user or user.get("is_active") is not True or user.get("password_version", 0) != version:
        raise UnauthorizedException()
    if not await RefreshSessionService(redis).session_is_active(sid, user_id):
        raise UnauthorizedException()
    return actor
