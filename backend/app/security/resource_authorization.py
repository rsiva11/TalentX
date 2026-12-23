"""Reusable object-level authorization for organization-owned resources.""" 
from collections.abc import Mapping
from typing import Any

from app.security.rbac import Permission, require_permission
from app.security.tenant_context import TenantContext
from app.security.tenant_isolation import require_same_tenant, require_tenant_context


def authorize_tenant_resource(
    context: TenantContext,
    resource: Mapping[str, Any] | None,
    *,
    permission: Permission,
) -> None:
    require_tenant_context(context)
    require_permission(context.role, permission)
    require_same_tenant(context, resource)
