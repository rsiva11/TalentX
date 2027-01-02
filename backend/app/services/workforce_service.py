"""Company admins manage recruiter memberships, never platform roles."""
from app.core.exceptions import ForbiddenException, NotFoundException
from app.repositories.workforce_repository import WorkforceRepository
from app.repositories.audit_repository import AuditRepository, AuditEvent
from app.schemas.workforce_schema import StaffMember, StaffPage
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context

class WorkforceService:
    def __init__(self, db):
        self.db = db
        self.repo = WorkforceRepository(db)
        self.audit = AuditRepository(db)

    async def authorize(self, token, tenant):
        actor = await resolve_tenant_context(self.db, token, tenant, permission=Permission.MEMBERS_MANAGE)
        if actor.role != OrganizationRole.ORGANIZATION_ADMIN:
            raise ForbiddenException()
        return actor

    async def view(self, row):
        user = await self.repo.user(row["user_id"])
        if user is None:
            raise NotFoundException("Recruiter account not found")
        return StaffMember(id=row["_id"], user_id=row["user_id"], full_name=user.get("full_name", ""),
                           email=user["email"], status=row["status"], department=row.get("department", ""))

    async def list(self, token, tenant, limit, offset):
        await self.authorize(token, tenant)
        rows, total = await self.repo.list(tenant, limit, offset)
        return StaffPage(members=[await self.view(row) for row in rows], total=total)

    async def update(self, token, tenant, member_id, body):
        actor = await self.authorize(token, tenant)
        row = await self.repo.update(tenant, member_id, body.status, body.department.strip())
        if row is None:
            raise NotFoundException("Recruiter membership not found")
        await self.audit.record(AuditEvent.HR_MEMBERSHIP_UPDATED, actor_id=actor.user_id,
                                target_id=member_id, tenant_id=tenant)
        return await self.view(row)
