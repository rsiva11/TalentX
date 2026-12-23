
"""TalentX asynchronous MongoDB connection management.""" 

import logging

from pymongo import AsyncMongoClient

from app.core.config import get_settings


logger = logging.getLogger(__name__)

client: AsyncMongoClient | None = None
database = None


async def connect_db() -> None:
    """Initialize the MongoDB connection."""

    global client, database

    if client is not None:
        return

    settings = get_settings()

    mongo_client = AsyncMongoClient(
        settings.mongodb_uri.get_secret_value(),
        maxPoolSize=settings.mongodb_max_pool_size,
        minPoolSize=settings.mongodb_min_pool_size,
        serverSelectionTimeoutMS=settings.mongodb_timeout_ms,
        connectTimeoutMS=settings.mongodb_timeout_ms,
    )

    try:
        await mongo_client.admin.command("ping")

    except BaseException:
        await mongo_client.close()

        logger.error("MongoDB connection failed")

        raise

    client = mongo_client

    database = client[settings.mongodb_database]

    logger.info("MongoDB connected successfully")


async def close_db() -> None:
    """Close the MongoDB connection."""

    global client, database

    if client is not None:

        try:
            await client.close()

        finally:
            client = None
            database = None

        logger.info("MongoDB connection closed")


def get_database():
    """Return the active MongoDB database."""

    if database is None:
        raise RuntimeError(
            "MongoDB connection is not initialized"
        )

    return database


async def check_database_health() -> bool:
    """Check MongoDB availability."""

    from pymongo.errors import PyMongoError

    try:
        db = get_database()

        await db.command("ping")

        return True

    except (PyMongoError, RuntimeError):
        return False
