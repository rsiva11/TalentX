"""Explicit, forward-only, idempotent database migrations."""
from collections.abc import Awaitable, Callable
from datetime import datetime, timezone

from pymongo.asynchronous.database import AsyncDatabase
from pymongo.errors import DuplicateKeyError

from app.database.collections import CollectionName, initialize_collections
from app.database.indexes import initialize_indexes


async def baseline(database: AsyncDatabase) -> None:
    await initialize_collections(database)
    await initialize_indexes(database)


async def identity_indexes(database: AsyncDatabase) -> None:
    """Ensure unique normalized login emails even after the baseline was applied."""
    await database[CollectionName.USERS.value].create_index(
        "email", unique=True, name="uq_users_email",
    )


MIGRATIONS: tuple[tuple[str, Callable[[AsyncDatabase], Awaitable[None]]], ...] = (
    ("0001_database_foundation", baseline),
    ("0002_identity_indexes", identity_indexes),
)


async def run_migrations(database: AsyncDatabase) -> list[str]:
    """Record successful migrations only; rerun safely after partial failure.

    Run as a single deployment job. Baseline DDL is idempotent; future
    non-idempotent migrations require explicit coordination.
    """
    ledger = database[CollectionName.MIGRATIONS.value]
    await ledger.create_index("version", unique=True, name="uq_migration_version")
    applied = []
    for version, migrate in MIGRATIONS:
        if await ledger.find_one({"version": version}) is not None:
            continue
        await migrate(database)
        try:
            await ledger.insert_one({
                "version": version, "applied_at": datetime.now(timezone.utc),
            })
        except DuplicateKeyError:
            continue
        applied.append(version)
    return applied
