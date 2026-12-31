import logging
from app.observability.guardrail_metrics import SecurityEvent, record_security_event
 
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from fastapi.utils import is_body_allowed_for_status_code
from starlette.exceptions import HTTPException as StarletteHTTPException
from pymongo.errors import DuplicateKeyError, PyMongoError
from redis.exceptions import RedisError

from app.core.exceptions import TalentXException
from app.guardrails.exceptions import InputGuardrailViolation
from app.inference.contracts import InvalidModelOutput
from app.utils.responses import error_response

logger = logging.getLogger(__name__)


def _error(status: int, message: str, code: str, details=None, headers=None) -> Response:
    if not is_body_allowed_for_status_code(status):
        return Response(status_code=status, headers=headers)
    return JSONResponse(
        status_code=status,
        content=error_response(message, code, details).model_dump(mode="json"),
        headers=headers,
    )


def _record_status(status):
    event = {401: SecurityEvent.AUTH_REJECTED, 403: SecurityEvent.ACCESS_DENIED,
             429: SecurityEvent.RATE_LIMITED}.get(status)
    if event is not None:
        record_security_event(event)


async def talentx_exception_handler(request: Request, exc: TalentXException) -> Response:
    _record_status(exc.status_code)
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return _error(exc.status_code, exc.message, exc.code, exc.details, headers)


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> Response:
    details = [
        {"field": ".".join(str(item) for item in error["loc"]), "type": error["type"]}
        for error in exc.errors()
    ]
    return _error(422, "Request validation failed", "VALIDATION_ERROR", details)


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> Response:
    _record_status(exc.status_code)
    messages = {
        400: "Invalid request", 401: "Authentication required", 403: "Access denied",
        404: "Resource not found", 405: "Method not allowed", 409: "Resource conflict",
        429: "Too many requests", 503: "Service temporarily unavailable",
    }
    return _error(exc.status_code, messages.get(exc.status_code, "Request failed"),
                  f"HTTP_{exc.status_code}", headers=exc.headers)


async def duplicate_key_exception_handler(request: Request, exc: DuplicateKeyError) -> Response:
    return _error(409, "Resource already exists", "DUPLICATE_RESOURCE")


async def database_exception_handler(request: Request, exc: PyMongoError) -> Response:
    logger.error("MongoDB operation failed: %s", type(exc).__name__)
    return _error(500, "Database operation failed", "DATABASE_ERROR")


async def redis_exception_handler(request: Request, exc: RedisError) -> Response:
    logger.error("Redis operation failed: %s", type(exc).__name__)
    return _error(503, "Cache service temporarily unavailable", "CACHE_SERVICE_ERROR")


async def unhandled_exception_handler(request: Request, exc: Exception) -> Response:
    logger.error("Unhandled application exception: %s", type(exc).__name__)
    return _error(500, "Internal server error", "INTERNAL_SERVER_ERROR")


async def input_guardrail_exception_handler(request: Request, exc: InputGuardrailViolation) -> Response:
    return _error(400, "AI input rejected", exc.code)


async def invalid_model_output_handler(request: Request, exc: InvalidModelOutput) -> Response:
    return _error(502, "AI response failed validation", "INVALID_MODEL_OUTPUT")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(InvalidModelOutput, invalid_model_output_handler)
    app.add_exception_handler(InputGuardrailViolation, input_guardrail_exception_handler)
    app.add_exception_handler(TalentXException, talentx_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(DuplicateKeyError, duplicate_key_exception_handler)
    app.add_exception_handler(PyMongoError, database_exception_handler)
    app.add_exception_handler(RedisError, redis_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
