"""Baseline indexes. Domain-specific uniqueness is added with domain schemas."""
from pymongo import ASCENDING, DESCENDING, IndexModel
from pymongo.asynchronous.database import AsyncDatabase

from app.database.collections import CollectionName
 

TENANT_COLLECTIONS = (
    CollectionName.ORGANIZATIONS, CollectionName.MEMBERSHIPS,
    CollectionName.CANDIDATES, CollectionName.JOBS, CollectionName.APPLICATIONS,
    CollectionName.RESUMES, CollectionName.RESUME_VERSIONS,
    CollectionName.INTERVIEWS, CollectionName.ASSESSMENTS,
    CollectionName.EVALUATIONS, CollectionName.AUDIT_LOGS,
    CollectionName.SUPPORT_QUERIES, CollectionName.WORKFLOWS,
)


async def initialize_indexes(database: AsyncDatabase) -> None:
    """Create named, repeatable indexes without dropping existing indexes."""
    for name in TENANT_COLLECTIONS:
        await database[name.value].create_indexes([
            IndexModel([("tenant_id", ASCENDING), ("_id", ASCENDING)],
                       name="ix_tenant_id"),
            IndexModel([("tenant_id", ASCENDING), ("created_at", DESCENDING),
                        ("_id", DESCENDING)], name="ix_tenant_created"),
        ])
    await database[CollectionName.USERS.value].create_index(
        "email", unique=True, name="uq_users_email",
    )
    await database[CollectionName.MIGRATIONS.value].create_index(
        "version", unique=True, name="uq_migration_version",
    )
