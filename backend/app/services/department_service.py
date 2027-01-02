"""Company-admin-only department catalogue; no role changes."""
from app.core.exceptions import ConflictException
from app.repositories.department_repository import DepartmentRepository
from app.repositories.audit_repository import AuditRepository, AuditEvent
from app.schemas.department_schema import DepartmentResponse
from app.security.tenant_context import resolve_tenant_context
from app.security.rbac import Permission

class DepartmentService:
    def __init__(self, db):
        self.db = db
        self.repo = DepartmentRepository(db)
        self.audit = AuditRepository(db)

    async def list(self, token, tenant):
        await resolve_tenant_context(self.db, token, tenant, permission=Permission.MEMBERS_MANAGE)
        return [DepartmentResponse.model_validate(d) for d in await self.repo.list(tenant)]

    async def create(self, token, tenant, body):
        actor = await resolve_tenant_context(self.db, token, tenant, permission=Permission.MEMBERS_MANAGE)
        item = await self.repo.create(tenant, body)
        if item is None:
            raise ConflictException("Department name exists or catalogue limit reached")
        await self.audit.record(AuditEvent.DEPARTMENT_UPDATED, actor_id=actor.user_id, target_id=item["id"], tenant_id=tenant)
        return DepartmentResponse.model_validate(item)

    async def update(self, token, tenant, department, body):
        actor = await resolve_tenant_context(self.db, token, tenant, permission=Permission.MEMBERS_MANAGE)
        item = await self.repo.update(tenant, department, body)
        if item is None:
            raise ConflictException("Department unavailable or name already in use")
        await self.audit.record(AuditEvent.DEPARTMENT_UPDATED, actor_id=actor.user_id, target_id=department, tenant_id=tenant)
        return DepartmentResponse.model_validate(item)
