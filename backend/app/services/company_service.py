"""Recruitment company profile with organization-admin-only editing.""" 
from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import BadRequestException, ForbiddenException, NotFoundException
from app.repositories.audit_repository import AuditRepository, AuditEvent
from app.repositories.company_repository import CompanyRepository
from app.schemas.company_schema import CompanyProfileResponse, CompanyProfileUpdate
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
