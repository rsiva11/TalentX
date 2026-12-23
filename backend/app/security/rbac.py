"""Deny-by-default platform and organization permission matrices.""" 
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
    ORGANIZATIONS_REVIEW = "platform:organizations:review"
    SUPPORTERS_INVITE = "platform:supporters:invite"
    SUPPORT_TICKETS_READ = "platform:support:tickets:read"
    SUPPORT_TICKETS_REPLY = "platform:support:tickets:reply"
    ORGANIZATION_MANAGE = "organization:manage"
    MEMBERS_MANAGE = "members:manage"
    JOBS_MANAGE = "jobs:manage"
    APPLICATIONS_REVIEW = "applications:review"
    SUPPORT_MANAGE = "support:manage"
    PROFILE_READ = "profile:read"


PLATFORM_ROLE_PERMISSIONS: dict[PlatformRole, frozenset[Permission]] = {
    PlatformRole.PLATFORM_ADMIN: frozenset({
        Permission.PLATFORM_MANAGE, Permission.ORGANIZATIONS_REVIEW,
        Permission.SUPPORTERS_INVITE, Permission.SUPPORT_TICKETS_READ,
        Permission.SUPPORT_TICKETS_REPLY,
    }),
    PlatformRole.SUPPORTER: frozenset({
        Permission.SUPPORT_TICKETS_READ, Permission.SUPPORT_TICKETS_REPLY,
    }),
}

ROLE_PERMISSIONS: dict[OrganizationRole, frozenset[Permission]] = {
    OrganizationRole.ORGANIZATION_ADMIN: frozenset({
        Permission.ORGANIZATION_MANAGE, Permission.MEMBERS_MANAGE,
        Permission.JOBS_MANAGE, Permission.APPLICATIONS_REVIEW,
        Permission.PROFILE_READ,
    }),
    OrganizationRole.RECRUITER: frozenset({
        Permission.JOBS_MANAGE, Permission.APPLICATIONS_REVIEW,
        Permission.PROFILE_READ,
    }),
    OrganizationRole.SUPPORTER: frozenset({Permission.PROFILE_READ}),
    OrganizationRole.CANDIDATE: frozenset({Permission.PROFILE_READ}),
}

ACCOUNT_ROLE_COMPATIBILITY: dict[OrganizationRole, frozenset[str]] = {
    OrganizationRole.ORGANIZATION_ADMIN: frozenset({"organization_admin"}),
    OrganizationRole.RECRUITER: frozenset({"hr"}),
    OrganizationRole.SUPPORTER: frozenset({"organization_supporter"}),
    OrganizationRole.CANDIDATE: frozenset({"candidate"}),
}


def require_permission(role: OrganizationRole, permission: Permission) -> None:
    try:
        resolved = OrganizationRole(role)
    except (TypeError, ValueError):
        raise ForbiddenException() from None
    if permission not in ROLE_PERMISSIONS.get(resolved, frozenset()):
        raise ForbiddenException()


def require_platform_permission(role: PlatformRole, permission: Permission) -> None:
    try:
        resolved = PlatformRole(role)
    except (TypeError, ValueError):
        raise ForbiddenException() from None
    if permission not in PLATFORM_ROLE_PERMISSIONS.get(resolved, frozenset()):
        raise ForbiddenException()


def account_can_hold_organization_role(account_type: str | None, role: OrganizationRole) -> bool:
    try:
        resolved = OrganizationRole(role)
    except (TypeError, ValueError):
        return False
    return account_type in ACCOUNT_ROLE_COMPATIBILITY.get(resolved, frozenset())
