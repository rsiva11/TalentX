"""Redis-backed periodic delivery pump; MongoDB remains authoritative."""
import asyncio
import logging
import sys
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from app.core.config import get_settings
from app.core.database import connect_db, close_db, get_database
from app.repositories.email_repository import EmailRepository
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


async def pump():
    settings = get_settings()
    if not settings.mcp_enabled or not settings.mcp_email_enabled:
        return
    await connect_db()
    try:
        repo = EmailRepository(get_database())
        await repo.ensure_indexes()
        await repo.reconcile()
        due = await repo.due(limit=5)
        if not due:
            return
        params = StdioServerParameters(command=sys.executable,
            args=["-m", "app.mcp.servers.recruitment_email_server"])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                for row in due:
                    try:
                        await session.call_tool("dispatch_approved_email",
                            arguments={"delivery_id": row["_id"]},
                            read_timeout_seconds=timedelta(seconds=90))
                    except Exception:
                        logger.warning("Email dispatch response unavailable; durable record retained")
                        break
    finally:
        await close_db()


@celery_app.task(name="talentx.email.pump", ignore_result=True, soft_time_limit=240, time_limit=270)
def pump_email():
    asyncio.run(pump())
