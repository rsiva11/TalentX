import asyncio 
import logging
 
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.database import check_database_health
from app.core.exception_handlers import register_exception_handlers
from app.database.redis import redis_manager
from app.lifespan import lifespan
from app.middleware.request_id_middleware import RequestIDMiddleware
from app.middleware.authentication_middleware import AuthenticationMiddleware
from app.middleware.security_headers_middleware import SecurityHeadersMiddleware


settings = get_settings()


logging.basicConfig(
    level=getattr(
        logging,
        settings.log_level.upper(),
        logging.INFO,
    ),
    format=(
        "%(asctime)s | %(levelname)s | "
        "%(name)s | %(message)s"
    ),
)

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:

    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "TalentX - AI-powered multi-agent "
            "recruitment and talent intelligence platform."
        ),
        debug=False,
        lifespan=lifespan,
        docs_url=(
            "/docs" if settings.is_development else None
        ),
        redoc_url=(
            "/redoc" if settings.is_development else None
        ),
        openapi_url=(
            "/openapi.json"
            if settings.is_development
            else None
        ),
    )

    register_exception_handlers(application)

    # The outer middleware supplies request correlation to all responses.
    application.add_middleware(SecurityHeadersMiddleware)
    application.add_middleware(RequestIDMiddleware)
    application.add_middleware(AuthenticationMiddleware)

    # CORS configuration

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=[
            "GET",
            "POST",
            "PUT",
            "PATCH",
            "DELETE",
            "OPTIONS",
        ],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Request-ID",
        ],
    )

    # Register versioned API router

    application.include_router(
        api_router,
        prefix=settings.api_v1_prefix,
    )

    # Root endpoint

    @application.get("/", tags=["System"])
    async def root():

        return {
            "application": settings.app_name,
            "version": settings.app_version,
            "status": "running",
        }

    # Liveness endpoint

    @application.get("/health/live", tags=["Health"])
    async def liveness():

        return {"status": "alive"}

    # MongoDB health endpoint

    @application.get("/health/database", tags=["Health"])
    async def database_health():

        healthy = await check_database_health()

        return JSONResponse(
            status_code=200 if healthy else 503,
            content={
                "service": "mongodb",
                "status": (
                    "healthy" if healthy else "unhealthy"
                ),
            },
        )

    # Redis health endpoint

    @application.get("/health/redis", tags=["Health"])
    async def redis_health():

        healthy = await redis_manager.health_check()

        return JSONResponse(
            status_code=200 if healthy else 503,
            content={
                "service": "redis",
                "status": (
                    "healthy" if healthy else "unhealthy"
                ),
            },
        )

    # Application readiness endpoint

    @application.get("/health/ready", tags=["Health"])
    async def readiness(request: Request):

        if not getattr(
            request.app.state, "ready", False
        ):
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready"},
            )

        mongodb_healthy, redis_healthy = (
            await asyncio.gather(
                check_database_health(),
                redis_manager.health_check(),
            )
        )

        ready = mongodb_healthy and redis_healthy

        return JSONResponse(
            status_code=200 if ready else 503,
            content={
                "status": (
                    "ready" if ready else "not_ready"
                ),
                "services": {
                    "mongodb": (
                        "healthy"
                        if mongodb_healthy
                        else "unhealthy"
                    ),
                    "redis": (
                        "healthy"
                        if redis_healthy
                        else "unhealthy"
                    ),
                },
            },
        )

    return application


app = create_app()
