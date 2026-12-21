"""Explicit role and permission definitions; no self-assigned privileges."""
from enum import StrEnum

from app.core.exceptions import ForbiddenException


class PlatformRole(StrEnum):
    PLATFORM_ADMIN = "platform_admin"
    SUPPORTER = "platform_supporter"


class OrganizationRole(StrEnum):
    ORGANIZATION_ADMIN = "organization_admin"
    RECRUITER = "recruiter"
    SUPPORTER = "supporter"
    CANDIDATE = "candidate"


class Permission(StrEnum):
    PLATFORM_MANAGE = "platform:manage"
    ORGANIZATION_MANAGE = "organization:manage"
    MEMBERS_MANAGE = "members:manage"
    JOBS_MANAGE = "jobs:manage"
    APPLICATIONS_REVIEW = "applications:review"
    SUPPORT_MANAGE = "support:manage"
    PROFILE_READ = "profile:read"


ROLE_PERMISSIONS: dict[OrganizationRole, frozenset[Permission]] = {
    OrganizationRole.ORGANIZATION_ADMIN: frozenset({
        Permission.ORGANIZATION_MANAGE, Permission.MEMBERS_MANAGE,
        Permission.JOBS_MANAGE, Permission.APPLICATIONS_REVIEW,
        Permission.SUPPORT_MANAGE, Permission.PROFILE_READ,
    }),
    OrganizationRole.RECRUITER: frozenset({
        Permission.JOBS_MANAGE, Permission.APPLICATIONS_REVIEW,
        Permission.PROFILE_READ,
    }),
    OrganizationRole.SUPPORTER: frozenset({
        Permission.SUPPORT_MANAGE, Permission.PROFILE_READ,
    }),
    OrganizationRole.CANDIDATE: frozenset({Permission.PROFILE_READ}),
}


def require_permission(role: OrganizationRole, permission: Permission) -> None:
    if permission not in ROLE_PERMISSIONS.get(role, frozenset()):
        raise ForbiddenException()
