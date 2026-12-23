import logging
 
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.api.health import router as health_router
from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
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

    # Health endpoints are registered independently of application setup.
    application.include_router(health_router)

    return application


app = create_app()
