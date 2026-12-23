"""MCP tool boundary for tenant-owned data."""
from bson import ObjectId

from app.guardrails.tools.tool_tenant_guard import guard_tool_tenant
from app.security.tenant_context import TenantContext

 
def authorize_mcp_tenant(context: TenantContext, requested_tenant_id: ObjectId) -> None:
    guard_tool_tenant(context, requested_tenant_id)
