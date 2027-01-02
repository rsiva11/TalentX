
"""TalentX application lifecycle management.""" 

import logging

from contextlib import asynccontextmanager, AsyncExitStack

from fastapi import FastAPI

from app.core.config import get_settings
from app.core.database import connect_db, close_db, get_database
from app.observability.telemetry_persistence import TelemetryPersistence
from app.database.redis import redis_manager
from app.orchestration.checkpoint_manager import close_checkpoint_saver


logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""

    settings = get_settings()

    app.state.ready = False

    logger.info(
        "Starting %s in %s environment",
        settings.app_name,
        settings.app_env,
    )

    async with AsyncExitStack() as stack:

        try:

            # Initialize MongoDB
            await connect_db()

            stack.push_async_callback(close_db)
            stack.callback(close_checkpoint_saver)

            logger.info("MongoDB initialization completed")

            # Initialize Redis
            await redis_manager.connect()

            stack.push_async_callback(
                redis_manager.disconnect
            )

            logger.info("Redis initialization completed")

            telemetry = TelemetryPersistence(get_database())
            await telemetry.start()
            stack.push_async_callback(telemetry.stop)

            # Application state
            app.state.settings = settings
            app.state.ready = True

            logger.info(
                "TalentX application startup completed"
            )

            yield

        finally:

            app.state.ready = False

            logger.info(
                "TalentX application shutting down"
            )

    logger.info(
        "TalentX application shutdown completed"
    )
