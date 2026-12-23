"""Recruitment company profile with organization-admin-only editing.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import BadRequestException, ConflictException, ForbiddenException, NotFoundException
from app.repositories.audit_repository import AuditRepository, AuditEvent
from app.repositories.company_repository import CompanyRepository
from app.repositories.membership_repository import MembershipRepository
from app.repositories.user_repository import UserRepository
from app.schemas.company_schema import (
    CompanyProfileResponse, CompanyProfileUpdate, CompanyEmployeeResponse,
    CompanyEmployeeListResponse, CompanyEmployeeStatusUpdate,
)
from app.security.rbac import OrganizationRole, Permission
from app.security.tenant_context import resolve_tenant_context


class CompanyService:
    def __init__(self, db: AsyncDatabase):
        self.db = db
        self.repository = CompanyRepository(db)
        self.members = MembershipRepository(db)
        self.users = UserRepository(db)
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
        actor = await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.ORGANIZATION_MANAGE,
        )
        if actor.role != OrganizationRole.ORGANIZATION_ADMIN:
            raise ForbiddenException("Company admin role required")
        changes = body.model_dump(exclude_unset=True)
        if not changes:
            raise BadRequestException("No company profile fields supplied")
        if any(changes.get(key) is None for key in ("name", "description") if key in changes):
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
        await self.audit.record(
            AuditEvent.COMPANY_PROFILE_UPDATED,
            actor_id=actor.user_id, target_id=tenant_id, tenant_id=tenant_id,
        )
        return self.profile(doc)

    async def _company_admin(self, token: str, tenant_id: ObjectId):
        context = await resolve_tenant_context(
            self.db, token, tenant_id, permission=Permission.MEMBERS_MANAGE,
        )
        if context.role != OrganizationRole.ORGANIZATION_ADMIN:
            raise ForbiddenException("Company admin role required")
        return context

    @staticmethod
    def _employee_view(membership: dict, user: dict) -> CompanyEmployeeResponse:
        return CompanyEmployeeResponse(
            user_id=str(membership["user_id"]),
            email=user["email"],
            full_name=user["full_name"],
            status=membership["status"],
            joined_at=membership["created_at"],
            updated_at=membership["updated_at"],
        )

    async def list_employees(
        self, token: str, tenant_id: ObjectId, limit: int, offset: int,
    ) -> CompanyEmployeeListResponse:
        """Company admins can inspect their own HR employees (not other tenants)."""
        await self._company_admin(token, tenant_id)
        memberships, total = await self.members.list_recruiters(tenant_id, limit, offset)
        employees = []
        for membership in memberships:
            user = await self.users.by_id(membership["user_id"])
            if user is not None and user.get("account_type") == "hr":
                employees.append(self._employee_view(membership, user))
        return CompanyEmployeeListResponse(
            employees=employees, total=total, limit=limit, offset=offset,
        )

    async def change_employee_status(
        self, token: str, tenant_id: ObjectId, employee_id: ObjectId,
        request: CompanyEmployeeStatusUpdate,
    ) -> CompanyEmployeeResponse:
        """Deactivate/reactivate only this tenant's HR membership, not global identity."""
        actor = await self._company_admin(token, tenant_id)
        user = await self.users.by_id(employee_id)
        if user is None or user.get("account_type") != "hr":
            raise NotFoundException("Company employee not found")
        if user.get("is_active") is not True or user.get("email_verified") is not True:
            raise ConflictException("Employee account must be active and verified")
        updated = await self.members.set_recruiter_status(
            tenant_id, employee_id, request.status,
        )
        if updated is None:
            raise ConflictException("Employee does not belong to this company or status is unchanged")
        await self.audit.record(
            AuditEvent.COMPANY_EMPLOYEE_DEACTIVATED if request.status == "inactive"
            else AuditEvent.COMPANY_EMPLOYEE_REACTIVATED,
            actor_id=actor.user_id, target_id=employee_id, tenant_id=tenant_id,
        )
        return self._employee_view(updated, user)

