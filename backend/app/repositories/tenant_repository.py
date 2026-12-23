"""Authorized MongoDB repository bound to one verified organization."""
from collections.abc import Mapping
from typing import Any 

from bson import ObjectId
from pymongo.asynchronous.database import AsyncDatabase

from app.core.exceptions import ForbiddenException
from app.repositories.base_repository import BaseRepository
from app.security.tenant_context import TenantContext
from app.security.tenant_isolation import (
    require_same_tenant, require_tenant_collection, require_tenant_context,
)


class TenantRepository(BaseRepository):
    """Only accepts verified context and explicitly tenant-owned collections."""

    def __init__(self, database: AsyncDatabase, collection_name: str, *, context: TenantContext):
        require_tenant_collection(collection_name)
        tenant_id = require_tenant_context(context)
        super().__init__(database, collection_name, tenant_id=tenant_id)
        self.context = context

    def require_resource_access(self, document: Mapping[str, Any] | None) -> None:
        require_same_tenant(self.context, document)

    async def get_required(self, resource_id: str | ObjectId, *, session=None) -> dict:
        """Fail closed without revealing whether a foreign resource exists."""
        doc = await self.get_by_id(resource_id, session=session)
        if doc is None:
            raise ForbiddenException("Resource unavailable")
        self.require_resource_access(doc)
        return doc
