"""Best-effort periodic persistence, tied to application lifespan."""
import asyncio
import logging
from time import time
from uuid import uuid4
from app.observability.agent_metrics import agent_snapshot
from app.observability.runtime_metrics import snapshot
from app.repositories.telemetry_repository import TelemetryRepository

logger = logging.getLogger(__name__)

class TelemetryPersistence:
    def __init__(self, db):
        self.repo = TelemetryRepository(db)
        self.worker = uuid4().hex
        self.task = None

    async def flush(self):
        try:
            async with asyncio.timeout(8):
                await self.repo.save(self.worker, int(time() // 60), snapshot(), agent_snapshot())
        except Exception:
            logger.warning("Runtime telemetry persistence unavailable")

    async def start(self):
        try:
            async with asyncio.timeout(8):
                await self.repo.initialize()
        except Exception:
            logger.warning("Runtime telemetry indexes unavailable; persistence disabled")
            return
        self.task = asyncio.create_task(self.run())

    async def run(self):
        while True:
            await self.flush()
            await asyncio.sleep(60)

    async def stop(self):
        if self.task is None:
            return
        self.task.cancel()
        try:
            await self.task
        except asyncio.CancelledError:
            pass
        await self.flush()
