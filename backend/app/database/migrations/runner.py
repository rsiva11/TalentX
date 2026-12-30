
"""Explicit, forward-only, idempotent database migrations."""

from collections.abc import Awaitable, Callable
from datetime import datetime, timezone

from pymongo import ASCENDING
from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.database.collections import CollectionName, initialize_collections
from app.database.indexes import initialize_indexes


async def baseline(database: AsyncDatabase) -> None:
    await initialize_collections(database)
    await initialize_indexes(database)


async def identity_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.USERS.value].create_index(
        "email",
        unique=True,
        name="uq_users_email",
    )


async def membership_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.MEMBERSHIPS.value].create_index(
        [
            ("tenant_id", ASCENDING),
            ("user_id", ASCENDING),
        ],
        unique=True,
        name="uq_tenant_user_membership",
    )

    await database[CollectionName.MEMBERSHIPS.value].create_index(
        [
            ("user_id", ASCENDING),
            ("status", ASCENDING),
        ],
        name="ix_user_membership_status",
    )


async def invitation_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.INVITATIONS.value].create_index(
        "token_hash",
        unique=True,
        name="uq_invitation_token_hash",
    )

    await database[CollectionName.INVITATIONS.value].create_index(
        [
            ("tenant_id", ASCENDING),
            ("email", ASCENDING),
            ("status", ASCENDING),
        ],
        name="ix_tenant_email_invitation",
    )


async def organization_application_indexes(
    database: AsyncDatabase,
) -> None:
    await database[CollectionName.ORGANIZATIONS.value].create_index(
        "admin_email",
        unique=True,
        name="uq_organization_admin_email",
    )

    await database[CollectionName.ORGANIZATIONS.value].create_index(
        [
            ("status", ASCENDING),
            ("created_at", ASCENDING),
        ],
        name="ix_organization_review_queue",
    )


async def supporter_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.SUPPORT_QUERIES.value].create_index(
        [
            ("candidate_id", ASCENDING),
            ("created_at", ASCENDING),
        ],
        name="ix_candidate_support_tickets",
    )

    await database[CollectionName.SUPPORT_QUERIES.value].create_index(
        [
            ("status", ASCENDING),
            ("created_at", ASCENDING),
        ],
        name="ix_support_ticket_queue",
    )


async def password_reset_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.PASSWORD_RESETS.value].create_index(
        "token_digest",
        unique=True,
        name="uq_password_reset_digest",
    )

    await database[CollectionName.PASSWORD_RESETS.value].create_index(
        [
            ("user_id", ASCENDING),
            ("status", ASCENDING),
        ],
        name="ix_user_password_reset_status",
    )

    await database[CollectionName.PASSWORD_RESETS.value].create_index(
        "expires_at",
        expireAfterSeconds=0,
        name="ttl_password_reset_expiry",
    )


async def tenant_resource_indexes(database: AsyncDatabase) -> None:
    """Index tenant-first query paths."""

    for collection in (
        CollectionName.JOBS,
        CollectionName.APPLICATIONS,
        CollectionName.RESUMES,
        CollectionName.RESUME_VERSIONS,
        CollectionName.INTERVIEWS,
        CollectionName.ASSESSMENTS,
        CollectionName.QUESTIONS,
        CollectionName.EVALUATIONS,
        CollectionName.CONVERSATIONS,
        CollectionName.MESSAGES,
        CollectionName.WORKFLOWS,
        CollectionName.KNOWLEDGE,
        CollectionName.ATS,
        CollectionName.HIRING,
    ):
        await database[collection.value].create_index(
            [
                ("tenant_id", ASCENDING),
                ("created_at", ASCENDING),
            ],
            name="ix_tenant_created_at",
        )


async def job_lifecycle_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.JOBS.value].create_index(
        [
            ("tenant_id", ASCENDING),
            ("status", ASCENDING),
            ("created_at", -1),
            ("_id", -1),
        ],
        name="ix_jobs_tenant_status_recent",
    )


async def published_job_search_indexes(
    database: AsyncDatabase,
) -> None:
    jobs = database[CollectionName.JOBS.value]

    await jobs.create_index(
        [
            ("status", ASCENDING),
            ("published_at", -1),
            ("_id", -1),
        ],
        name="ix_jobs_published_recent",
    )

    await jobs.create_index(
        [
            ("status", ASCENDING),
            ("employment_type", ASCENDING),
            ("work_mode", ASCENDING),
            ("published_at", -1),
        ],
        name="ix_jobs_public_type_mode",
    )


async def application_submission_indexes(
    database: AsyncDatabase,
) -> None:
    applications = database[CollectionName.APPLICATIONS.value]

    await applications.create_index(
        [
            ("tenant_id", ASCENDING),
            ("job_id", ASCENDING),
            ("candidate_id", ASCENDING),
        ],
        unique=True,
        name="uq_application_tenant_job_candidate",
    )

    await applications.create_index(
        [
            ("candidate_id", ASCENDING),
            ("submitted_at", -1),
            ("_id", -1),
        ],
        name="ix_candidate_applications_recent",
    )


async def application_status_indexes(
    database: AsyncDatabase,
) -> None:
    applications = database[CollectionName.APPLICATIONS.value]

    await applications.create_index(
        [
            ("tenant_id", ASCENDING),
            ("status", ASCENDING),
            ("submitted_at", -1),
            ("_id", -1),
        ],
        name="ix_application_tenant_status_recent",
    )

    await applications.create_index(
        [
            ("tenant_id", ASCENDING),
            ("job_id", ASCENDING),
            ("submitted_at", -1),
            ("_id", -1),
        ],
        name="ix_application_tenant_job_recent",
    )


async def candidate_resume_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.RESUMES.value].create_index(
        [
            ("candidate_id", ASCENDING),
            ("created_at", -1),
            ("_id", -1),
        ],
        name="ix_candidate_resumes_recent",
    )

    await database["candidate_resume_files.files"].create_index(
        [
            ("metadata.candidate_id", ASCENDING),
            ("uploadDate", -1),
        ],
        name="ix_candidate_resume_files_owner",
    )


async def resume_builder_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.RESUME_VERSIONS.value].create_index(
        [
            ("candidate_id", ASCENDING),
            ("updated_at", -1),
            ("_id", -1),
        ],
        name="ix_resume_drafts_by_candidate",
    )


async def assessment_indexes(database: AsyncDatabase) -> None:
    await database[CollectionName.ASSESSMENTS.value].create_index(
        [
            ("tenant_id", ASCENDING),
            ("job_id", ASCENDING),
            ("created_at", -1),
        ],
        name="ix_assessment_tenant_job",
    )

    await database[CollectionName.EVALUATIONS.value].create_index(
        [
            ("assessment_id", ASCENDING),
            ("application_id", ASCENDING),
        ],
        unique=True,
        name="uq_assessment_application_attempt",
    )

    await database[CollectionName.EVALUATIONS.value].create_index(
        [
            ("tenant_id", ASCENDING),
            ("assessment_id", ASCENDING),
            ("submitted_at", -1),
        ],
        name="ix_assessment_tenant_results",
    )


async def interview_indexes(database: AsyncDatabase) -> None:
    interviews = database[CollectionName.INTERVIEWS.value]

    await interviews.create_index(
        [
            ("tenant_id", ASCENDING),
            ("application_id", ASCENDING),
        ],
        unique=True,
        name="uq_interview_tenant_application",
    )

    await interviews.create_index(
        [
            ("candidate_id", ASCENDING),
            ("scheduled_at", -1),
        ],
        name="ix_interview_candidate_schedule",
    )

    await interviews.create_index(
        [
            ("tenant_id", ASCENDING),
            ("scheduled_at", -1),
        ],
        name="ix_interview_tenant_schedule",
    )

    await interviews.create_index(
        [
            ("status", ASCENDING),
            ("expires_at", ASCENDING),
        ],
        name="ix_interview_expiration",
    )


async def hiring_approval_indexes(database: AsyncDatabase) -> None:
    hiring = database[CollectionName.HIRING.value]

    await hiring.create_index(
        [
            ("tenant_id", ASCENDING),
            ("application_id", ASCENDING),
        ],
        unique=True,
        name="uq_hiring_tenant_application",
    )

    await hiring.create_index(
        [
            ("tenant_id", ASCENDING),
            ("status", ASCENDING),
            ("recommended_at", -1),
            ("_id", -1),
        ],
        name="ix_hiring_tenant_status_queue",
    )

    await hiring.create_index(
        [
            ("candidate_id", ASCENDING),
            ("application_id", ASCENDING),
        ],
        name="ix_hiring_candidate_application",
    )


async def notification_indexes(database: AsyncDatabase) -> None:
    notifications = database[CollectionName.NOTIFICATIONS.value]

    await notifications.create_index(
        [
            ("recipient_id", ASCENDING),
            ("event_key", ASCENDING),
        ],
        name="uq_notification_recipient_event",
        unique=True,
    )

    await notifications.create_index(
        [
            ("recipient_id", ASCENDING),
            ("created_at", -1),
            ("_id", -1),
        ],
        name="ix_notification_recipient_recent",
    )

    await notifications.create_index(
        [
            ("recipient_id", ASCENDING),
            ("read_at", ASCENDING),
            ("created_at", -1),
        ],
        name="ix_notification_unread",
    )


async def routed_support_indexes(database: AsyncDatabase) -> None:
    tickets = database[CollectionName.SUPPORT_QUERIES.value]

    await tickets.create_index(
        [
            ("destination", ASCENDING),
            ("tenant_id", ASCENDING),
            ("status", ASCENDING),
            ("created_at", -1),
        ],
        name="ix_support_destination_tenant_status",
    )


async def auth_audit_indexes(database: AsyncDatabase) -> None:
    audit_logs = database[CollectionName.AUDIT_LOGS.value]

    await audit_logs.create_index(
        [
            ("occurred_at", -1),
            ("_id", -1),
        ],
        name="ix_auth_audit_recent",
    )

    await audit_logs.create_index(
        [
            ("actor_id", ASCENDING),
            ("occurred_at", -1),
        ],
        name="ix_auth_audit_actor",
    )

    await audit_logs.create_index(
        [
            ("event", ASCENDING),
            ("occurred_at", -1),
        ],
        name="ix_auth_audit_event",
    )


# ============================================================
# MIGRATION 0021
# Fix nullable tenant_id in audit logs
# ============================================================


async def audit_log_nullable_tenant(
    database: AsyncDatabase,
) -> None:
    """Allow platform-level audit events without a tenant."""

    from copy import deepcopy

    from app.database.collections import BASE_VALIDATOR

    collection_name = CollectionName.AUDIT_LOGS.value

    options = await database[collection_name].options()

    validator = deepcopy(
        options.get("validator") or BASE_VALIDATOR
    )

    schema = validator["$jsonSchema"]

    properties = schema.setdefault("properties", {})

    properties["tenant_id"] = {
        "bsonType": ["objectId", "null"],
    }

    await database.command(
        {
            "collMod": collection_name,
            "validator": validator,
            "validationLevel": "strict",
            "validationAction": "error",
        }
    )


async def recruitment_email_indexes(database: AsyncDatabase) -> None:
    await initialize_collections(database)
    emails = database[CollectionName.RECRUITMENT_EMAILS.value]
    await emails.create_index([("tenant_id", 1), ("created_at", -1), ("_id", -1)],
                              name="ix_recruitment_email_history")
    await emails.create_index([("status", 1), ("next_attempt_at", 1)],
                              name="ix_recruitment_email_due")
    await emails.create_index([("status", 1), ("lease_until", 1)],
                              name="ix_recruitment_email_lease")


async def interview_on_demand_indexes(database: AsyncDatabase) -> None:
    """Index self-paced interview windows; retain legacy scheduled indexes for old records."""
    interviews = database[CollectionName.INTERVIEWS.value]
    await interviews.create_index(
        [("candidate_id", 1), ("sent_at", -1), ("_id", -1)],
        name="ix_interview_candidate_invited_recent",
    )
    await interviews.create_index(
        [("tenant_id", 1), ("sent_at", -1), ("_id", -1)],
        name="ix_interview_tenant_invited_recent",
    )


# ============================================================
# MIGRATION REGISTRY
# All migration functions must be defined above this registry.
# ============================================================


MIGRATIONS: tuple[
    tuple[str, Callable[[AsyncDatabase], Awaitable[None]]],
    ...
] = (
    ("0001_database_foundation", baseline),
    ("0002_identity_indexes", identity_indexes),
    ("0003_membership_indexes", membership_indexes),
    ("0004_hr_invitation_indexes", invitation_indexes),
    (
        "0005_organization_application_indexes",
        organization_application_indexes,
    ),
    ("0006_supporter_indexes", supporter_indexes),
    ("0007_password_reset_indexes", password_reset_indexes),
    ("0008_tenant_resource_indexes", tenant_resource_indexes),
    ("0009_auth_audit_indexes", auth_audit_indexes),
    ("0010_job_lifecycle_indexes", job_lifecycle_indexes),
    ("0011_published_job_search_indexes", published_job_search_indexes),
    (
        "0012_application_submission_indexes",
        application_submission_indexes,
    ),
    ("0013_application_status_indexes", application_status_indexes),
    ("0014_candidate_resume_indexes", candidate_resume_indexes),
    ("0015_resume_builder_indexes", resume_builder_indexes),
    ("0016_assessment_indexes", assessment_indexes),
    ("0017_interview_indexes", interview_indexes),
    ("0018_hiring_approval_indexes", hiring_approval_indexes),
    ("0019_notification_indexes", notification_indexes),
    ("0020_routed_support_indexes", routed_support_indexes),
    ("0021_audit_log_nullable_tenant", audit_log_nullable_tenant),
    ("0022_recruitment_email_indexes", recruitment_email_indexes),
    ("0023_interview_on_demand_indexes", interview_on_demand_indexes),
)


# ============================================================
# MIGRATION EXECUTION
# ============================================================


async def run_migrations(database: AsyncDatabase) -> list[str]:
    """Execute pending migrations and record applied versions."""

    ledger = database[CollectionName.MIGRATIONS.value]

    await ledger.create_index(
        "version",
        unique=True,
        name="uq_migration_version",
    )

    applied: list[str] = []

    for version, migrate in MIGRATIONS:

        existing = await ledger.find_one(
            {"version": version}
        )

        if existing is not None:
            continue

        await migrate(database)

        try:
            await ledger.insert_one(
                {
                    "version": version,
                    "applied_at": datetime.now(timezone.utc),
                }
            )

        except DuplicateKeyError:
            continue

        applied.append(version)

    return applied
