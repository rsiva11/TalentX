
"""Central collection registry and baseline MongoDB validators."""

from copy import deepcopy
from enum import StrEnum

from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import CollectionInvalid


class CollectionName(StrEnum):
    USERS = "users"
    TENANTS = "tenants"
    ORGANIZATIONS = "organizations"
    MEMBERSHIPS = "memberships"
    CANDIDATES = "candidates"
    JOBS = "jobs"
    APPLICATIONS = "applications"
    RESUMES = "resumes"
    RESUME_VERSIONS = "resume_versions"
    INTERVIEWS = "interviews"
    MOCK_INTERVIEWS = "mock_interviews"
    ASSESSMENTS = "assessments"
    QUESTIONS = "questions"
    EVALUATIONS = "evaluations"
    AUDIT_LOGS = "audit_logs"
    SUPPORT_QUERIES = "support_queries"
    CONVERSATIONS = "conversations"
    MESSAGES = "messages"
    NOTIFICATIONS = "notifications"
    RECRUITMENT_EMAILS = "recruitment_emails"
    WORKFLOWS = "workflows"
    SESSIONS = "sessions"
    PASSWORD_RESETS = "password_resets"
    INVITATIONS = "invitations"
    CONSENTS = "consents"
    OUTBOX = "outbox"
    KNOWLEDGE = "knowledge"
    BILLING = "billing"
    USAGE = "usage"
    CAREER = "career"
    COMMUNITY = "community"
    MODERATION = "moderation"
    ATS = "ats"
    HIRING = "hiring"
    MIGRATIONS = "_schema_migrations"


BASE_VALIDATOR = {
    "$jsonSchema": {
        "bsonType": "object",
        "properties": {
            "_id": {
                "bsonType": "objectId"
            },
            "tenant_id": {
                "bsonType": "objectId"
            },
            "created_at": {
                "bsonType": "date"
            },
            "updated_at": {
                "bsonType": "date"
            },
        },
    }
}


# Audit events can belong to the platform or a company.
AUDIT_LOG_VALIDATOR = deepcopy(BASE_VALIDATOR)

AUDIT_LOG_VALIDATOR["$jsonSchema"]["properties"]["tenant_id"] = {
    "bsonType": ["objectId", "null"]
}


COLLECTION_VALIDATORS = {
    CollectionName.AUDIT_LOGS: AUDIT_LOG_VALIDATOR,
}


async def initialize_collections(
    database: AsyncDatabase,
) -> None:
    """Create missing collections with appropriate validators."""

    existing = set(await database.list_collection_names())

    for name in CollectionName:

        if name.value in existing:
            continue

        validator = COLLECTION_VALIDATORS.get(
            name,
            BASE_VALIDATOR,
        )

        options = (
            {}
            if name == CollectionName.MIGRATIONS
            else {
                "validator": validator,
                "validationLevel": "strict",
                "validationAction": "error",
            }
        )

        try:
            await database.create_collection(
                name.value,
                **options,
            )

        except CollectionInvalid:
            if name.value not in await database.list_collection_names():
                raise
