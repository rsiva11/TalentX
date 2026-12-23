"""Transaction helpers for the existing async MongoDB client."""
from collections.abc import Awaitable, Callable
from typing import TypeVar
 
from pymongo.asynchronous.client_session import AsyncClientSession
from pymongo.read_concern import ReadConcern
from pymongo.write_concern import WriteConcern
from pymongo.read_preferences import ReadPreference

from app.core.database import get_database

T = TypeVar("T")


async def run_transaction(callback: Callable[[AsyncClientSession], Awaitable[T]]) -> T:
    """Execute a database-only callback with driver-managed transaction retries.

    Pass the supplied session to every repository operation. The callback can
    run more than once; do not send emails, call MCP tools, or perform other
    external side effects inside it. Use an outbox record instead.
    """
    database = get_database()
    async with database.client.start_session() as session:
        return await session.with_transaction(
            callback,
            read_concern=ReadConcern("snapshot"),
            write_concern=WriteConcern("majority"),
            read_preference=ReadPreference.PRIMARY,
        )
