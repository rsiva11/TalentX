"""Strictly separated, signed access and refresh JWTs.""" 
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from bson import ObjectId
from jwt.exceptions import InvalidTokenError

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException

ISSUER = "talentx"
ACCESS_AUDIENCE = "talentx-api"
REFRESH_AUDIENCE = "talentx-refresh"


def _encode(user_id: ObjectId, *, audience: str, kind: str, ttl: int,
            sid: str | None = None, password_version: int | None = None) -> tuple[str, str]:
    if not isinstance(user_id, ObjectId):
        raise ValueError("User id must be an ObjectId")
    settings = get_settings()
    now = datetime.now(timezone.utc)
    jti = uuid4().hex
    payload = {
        "sub": str(user_id), "iss": ISSUER, "aud": audience,
        "iat": now, "nbf": now, "exp": now + timedelta(seconds=ttl),
        "jti": jti, "typ": kind,
    }
    if sid is not None:
        payload["sid"] = sid
    if password_version is not None:
        payload["pwdv"] = password_version
    return jwt.encode(
        payload, settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    ), jti


def issue_access_token(user_id: ObjectId, sid: str, password_version: int = 0) -> tuple[str, int]:
    if not isinstance(sid, str) or len(sid) != 32:
        raise ValueError("Invalid access session id")
    ttl = get_settings().access_token_expire_minutes * 60
    token, _ = _encode(user_id, audience=ACCESS_AUDIENCE, kind="access", ttl=ttl,
                       sid=sid, password_version=password_version)
    return token, ttl


def issue_refresh_token(user_id: ObjectId, sid: str, password_version: int = 0) -> tuple[str, str, int]:
    if not isinstance(sid, str) or len(sid) != 32:
        raise ValueError("Invalid refresh session id")
    ttl = get_settings().refresh_token_expire_days * 86400
    token, jti = _encode(user_id, audience=REFRESH_AUDIENCE, kind="refresh",
                         ttl=ttl, sid=sid, password_version=password_version)
    return token, jti, ttl


def _decode(token: str, *, audience: str, kind: str) -> dict:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm], audience=audience,
            issuer=ISSUER,
            options={"require": ["sub", "exp", "iat", "nbf", "jti", "iss", "aud", "typ"]},
            leeway=5,
        )
        if payload.get("typ") != kind or not isinstance(payload.get("sub"), str):
            raise UnauthorizedException("Invalid token type")
        if not ObjectId.is_valid(payload["sub"]):
            raise UnauthorizedException("Invalid token subject")
        if not isinstance(payload.get("jti"), str) or len(payload["jti"]) != 32:
            raise UnauthorizedException("Invalid token ID")
        return payload
    except (InvalidTokenError, TypeError, KeyError, ValueError):
        raise UnauthorizedException("Invalid or expired token") from None


def decode_access_claims(token: str) -> tuple[ObjectId, str, int]:
    payload = _decode(token, audience=ACCESS_AUDIENCE, kind="access")
    sid = payload.get("sid")
    version = payload.get("pwdv")
    if not isinstance(sid, str) or len(sid) != 32:
        raise UnauthorizedException("Invalid access session")
    if type(version) is not int or version < 0:
        raise UnauthorizedException("Invalid access password version")
    return ObjectId(payload["sub"]), sid, version


def decode_access_token(token: str) -> ObjectId:
    return decode_access_claims(token)[0]


def decode_refresh_token(token: str) -> tuple[ObjectId, str, str]:
    payload = _decode(token, audience=REFRESH_AUDIENCE, kind="refresh")
    sid = payload.get("sid")
    if not isinstance(sid, str) or len(sid) != 32:
        raise UnauthorizedException("Invalid refresh session")
    return ObjectId(payload["sub"]), sid, payload["jti"]


def decode_refresh_password_version(token: str) -> int:
    """Read a validated refresh JWT password version."""
    payload = _decode(token, audience=REFRESH_AUDIENCE, kind="refresh")
    version = payload.get("pwdv", 0)
    if not isinstance(version, int) or isinstance(version, bool) or version < 0:
        raise UnauthorizedException("Invalid refresh password version")
    return version
