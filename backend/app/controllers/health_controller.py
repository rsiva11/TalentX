"""Transport response mapping for system health checks."""
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.services.health_service import HealthService


class HealthController:
    def __init__(self, service: HealthService):
        self.service = service

    def root(self) -> dict:
        settings = get_settings()
        return {"application": settings.app_name, "version": settings.app_version, "status": "running"}

    def liveness(self) -> dict:
        return {"status": "alive"}

    async def database(self) -> JSONResponse:
        healthy = await self.service.mongodb()
        return JSONResponse(
            status_code=200 if healthy else 503,
            content={"service": "mongodb", "status": "healthy" if healthy else "unhealthy"},
        )

    async def redis(self) -> JSONResponse:
        healthy = await self.service.redis()
        return JSONResponse(
            status_code=200 if healthy else 503,
            content={"service": "redis", "status": "healthy" if healthy else "unhealthy"},
        )

    async def readiness(self, is_ready: bool) -> JSONResponse:
        if not is_ready:
            return JSONResponse(status_code=503, content={"status": "not_ready"})
        mongodb_healthy, redis_healthy = await self.service.dependencies()
        ready = mongodb_healthy and redis_healthy
        return JSONResponse(
            status_code=200 if ready else 503,
            content={
                "status": "ready" if ready else "not_ready",
                "services": {
                    "mongodb": "healthy" if mongodb_healthy else "unhealthy",
                    "redis": "healthy" if redis_healthy else "unhealthy",
                },
            },
        )
