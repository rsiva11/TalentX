"""Tenant boundary policy for TalentX recruitment resources. 

The caller must obtain TenantContext through verified JWT, user, organization
and membership checks. Request-provided tenant IDs are only selectors and do
not themselves grant access.
"""
from collections.abc import Mapping
from typing import Any

from bson import ObjectId

from app.core.exceptions import ForbiddenException
from app.database.collections import CollectionName
from app.security.tenant_context import TenantContext

# Global identity, support, audit and billing records are deliberately excluded.
TENANT_SCOPED_COLLECTIONS: frozenset[str] = frozenset({
    CollectionName.JOBS.value,
    CollectionName.APPLICATIONS.value,
    CollectionName.RESUMES.value,
    CollectionName.RESUME_VERSIONS.value,
    CollectionName.INTERVIEWS.value,
    CollectionName.ASSESSMENTS.value,
    CollectionName.QUESTIONS.value,
    CollectionName.EVALUATIONS.value,
    CollectionName.CONVERSATIONS.value,
    CollectionName.MESSAGES.value,
    CollectionName.WORKFLOWS.value,
    CollectionName.KNOWLEDGE.value,
    CollectionName.ATS.value,
    CollectionName.HIRING.value,
})


def require_tenant_context(context: TenantContext) -> ObjectId:
    if (
        not isinstance(context, TenantContext)
        or not isinstance(context.user_id, ObjectId)
        or not isinstance(context.tenant_id, ObjectId)
    ):
        raise ForbiddenException("Verified organization context required")
    return context.tenant_id


def require_tenant_collection(collection_name: str) -> None:
    if collection_name not in TENANT_SCOPED_COLLECTIONS:
        raise ForbiddenException("Collection cannot be accessed using a tenant repository")


def require_same_tenant(context: TenantContext, document: Mapping[str, Any] | None) -> None:
    """Reject cross-tenant resources before using their content or identifiers."""
    tenant_id = require_tenant_context(context)
    if not isinstance(document, Mapping) or document.get("tenant_id") != tenant_id:
        raise ForbiddenException("Resource is outside your organization")
