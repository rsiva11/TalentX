"""Guard tenant-scoped agent tool calls before database access."""
from bson import ObjectId 

from app.core.exceptions import ForbiddenException
from app.security.tenant_context import TenantContext
from app.security.tenant_isolation import require_tenant_context


def guard_tool_tenant(context: TenantContext, requested_tenant_id: ObjectId) -> None:
    """An LLM-supplied tenant ID never overrides the verified request context."""
    tenant_id = require_tenant_context(context)
    if not isinstance(requested_tenant_id, ObjectId) or requested_tenant_id != tenant_id:
        raise ForbiddenException("Agent tool tenant mismatch")
