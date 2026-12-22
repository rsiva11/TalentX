"""Company profile access and employee lifecycle with server-side tenant authorization."""
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.repositories.audit_repository import AuditRepository, AuditEvent
from app.repositories.company_repository import CompanyRepository
from app.schemas.company_schema import (
    CompanyProfileResponse, CompanyProfileUpdate, EmployeeDirectoryResponse,
    EmployeeResponse, EmployeeStatusUpdate,
)
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context


class CompanyService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.repository = CompanyRepository(db)
        self.audit = AuditRepository(db)

    @staticmethod
    def profile(doc: dict) -> CompanyProfileResponse:
        return CompanyProfileResponse(
            organization_id=str(doc["_id"]), name=doc["name"],
            website=doc.get("website"), description=doc.get("description") or "",
            created_at=doc["created_at"], updated_at=doc["updated_at"],
        )

    async def get_profile(self, token: str, tenant_id: ObjectId) -> CompanyProfileResponse:
        await resolve_tenant_context(self.db, token, tenant_id)
        doc = await self.repository.company(tenant_id)
        if doc is None:
            raise NotFoundException("Company not found")
        return self.profile(doc)

    async def update_profile(self, token: str, tenant_id: ObjectId,
                             body: CompanyProfileUpdate) -> CompanyProfileResponse:
        actor = await self._admin(token, tenant_id)
        changes = body.model_dump(exclude_unset=True)
        if not changes:
            raise BadRequestException("No company profile fields supplied")
        if any(value is None for key, value in changes.items() if key in ("name", "description")):
            raise BadRequestException("Name and description cannot be null")
        if "name" in changes:
            changes["name"] = changes["name"].strip()
            if len(changes["name"]) < 2:
                raise BadRequestException("Company name is too short")
        if "description" in changes:
            changes["description"] = changes["description"].strip()
        if "website" in changes:
            changes["website"] = str(changes["website"]) if changes["website"] else None
        doc = await self.repository.update_company(tenant_id, changes)
        if doc is None:
            raise NotFoundException("Company not found")
        await self.audit.record(AuditEvent.COMPANY_PROFILE_UPDATED, actor_id=actor.user_id,
                                target_id=tenant_id, tenant_id=tenant_id)
        return self.profile(doc)

    async def _admin(self, token: str, tenant_id: ObjectId):
        context = await resolve_tenant_context(self.db, token, tenant_id,
                                               permission=Permission.MEMBERS_MANAGE)
        if context.role != OrganizationRole.ORGANIZATION_ADMIN:
            raise ForbiddenException("Company admin role required")
        return context

    async def _serialize_employee(self, membership: dict) -> EmployeeResponse:
        user = await self.repository.user(membership["user_id"])
        if user is None:
            raise NotFoundException("Employee account not found")
        return EmployeeResponse(
            membership_id=str(membership["_id"]), user_id=str(membership["user_id"]),
            full_name=user["full_name"], email=user["email"],
            role=membership["role"], status=membership["status"],
            joined_at=membership["created_at"],
        )

    async def list_employees(self, token: str, tenant_id: ObjectId,
                             limit: int, offset: int) -> EmployeeDirectoryResponse:
        await self._admin(token, tenant_id)
        members, total = await self.repository.list_employees(tenant_id, limit, offset)
        return EmployeeDirectoryResponse(
            employees=[await self._serialize_employee(member) for member in members],
            total=total, limit=limit, offset=offset,
        )

    async def get_employee(self, token: str, tenant_id: ObjectId,
                           membership_id: ObjectId) -> EmployeeResponse:
        await self._admin(token, tenant_id)
        member = await self.repository.employee(tenant_id, membership_id)
        if member is None:
            raise NotFoundException("Employee not found")
        return await self._serialize_employee(member)

    async def set_employee_status(self, token: str, tenant_id: ObjectId,
                                  membership_id: ObjectId,
                                  body: EmployeeStatusUpdate) -> EmployeeResponse:
        actor = await self._admin(token, tenant_id)
        member = await self.repository.employee(tenant_id, membership_id)
        if member is None:
            raise NotFoundException("Employee not found")
        if member["user_id"] == actor.user_id or member["role"] == "organization_admin":
            raise ForbiddenException("Company admins cannot be suspended through employee management")
        user = await self.repository.user(member["user_id"])
        if user is None or user.get("is_active") is not True:
            raise ConflictException("Employee account is inactive")
        if member["status"] == body.status:
            raise ConflictException("Employee already has the requested status")
        updated = await self.repository.set_employee_status(
            tenant_id, membership_id, member["status"], body.status,
        )
        if updated is None:
            raise ConflictException("Employee status changed; retry")
        await self.audit.record(
            AuditEvent.EMPLOYEE_SUSPENDED if body.status == "suspended"
            else AuditEvent.EMPLOYEE_REACTIVATED,
            actor_id=actor.user_id, target_id=member["user_id"], tenant_id=tenant_id,
        )
        return await self._serialize_employee(updated)
