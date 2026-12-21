"""Central collection registry and baseline MongoDB validators."""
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
    ASSESSMENTS = "assessments"
    QUESTIONS = "questions"
    EVALUATIONS = "evaluations"
    AUDIT_LOGS = "audit_logs"
    SUPPORT_QUERIES = "support_queries"
    CONVERSATIONS = "conversations"
    MESSAGES = "messages"
    NOTIFICATIONS = "notifications"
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


# Only baseline types are enforced until domain schemas are finalized.
BASE_VALIDATOR = {"$jsonSchema": {
    "bsonType": "object",
    "properties": {
        "_id": {"bsonType": "objectId"},
        "tenant_id": {"bsonType": "objectId"},
        "created_at": {"bsonType": "date"},
        "updated_at": {"bsonType": "date"},
    },
}}


async def initialize_collections(database: AsyncDatabase) -> None:
    """Create missing collections without altering existing data or validators."""
    existing = set(await database.list_collection_names())
    for name in CollectionName:
        if name.value in existing:
            continue
        options = {} if name == CollectionName.MIGRATIONS else {
            "validator": BASE_VALIDATOR,
            "validationLevel": "strict",
            "validationAction": "error",
        }
        try:
            await database.create_collection(name.value, **options)
        except CollectionInvalid:
            # Another initializer may have created it concurrently.
            if name.value not in await database.list_collection_names():
                raise
