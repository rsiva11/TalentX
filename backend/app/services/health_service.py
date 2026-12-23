"""Dependency probes for system health; no HTTP or presentation logic."""
import asyncio

from app.core.database import check_database_health
from app.database.redis import redis_manager


class HealthService:
    async def mongodb(self) -> bool:
        return await check_database_health()

    async def redis(self) -> bool:
        return await redis_manager.health_check()

    async def dependencies(self) -> tuple[bool, bool]:
        mongo, redis = await asyncio.gather(self.mongodb(), self.redis())
        return mongo, redis
