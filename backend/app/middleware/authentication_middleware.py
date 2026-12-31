"""Enforce live session and password version on every bearer-authenticated API call.

Authentication is fail-closed: a valid JWT alone is not sufficient.
""" 
from fastapi import Request
from app.observability.guardrail_metrics import SecurityEvent, record_security_event
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.database import get_database
from app.database.collections import CollectionName
from app.database.redis import redis_manager
from app.security.jwt_manager import decode_access_claims
from app.services.refresh_session_service import RefreshSessionService


class AuthenticationMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if not request.url.path.startswith("/api/v1/"):
            return await call_next(request)
        authorization = request.headers.get("authorization")
        if not authorization:
            return await call_next(request)
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token.strip():
            record_security_event(SecurityEvent.AUTH_REJECTED)
            return JSONResponse(
                status_code=401,
                content={"success": False, "message": "Invalid authorization header"},
            )
        try:
            user_id, sid, password_version = decode_access_claims(token.strip())
            sessions = RefreshSessionService(redis_manager.client)
            if not await sessions.session_is_active(sid, user_id):
                record_security_event(SecurityEvent.AUTH_REJECTED)
                return JSONResponse(
                    status_code=401,
                    content={"success": False, "message": "Session expired or revoked"},
                )
            db = get_database()
            user = await db[CollectionName.USERS.value].find_one(
                {"_id": user_id, "is_active": True},
                projection={"password_version": 1},
            )
            if user is None or user.get("password_version", 0) != password_version:
                record_security_event(SecurityEvent.AUTH_REJECTED)
                return JSONResponse(
                    status_code=401,
                    content={"success": False, "message": "Session expired or revoked"},
                )
        except Exception:
            # Do not disclose JWT details or allow access during backend outages.
            record_security_event(SecurityEvent.AUTH_REJECTED)
            return JSONResponse(
                status_code=401,
                content={"success": False, "message": "Invalid or unavailable session"},
            )
        return await call_next(request)
