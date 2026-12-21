"""Short-lived, signed access tokens. No refresh-token issuance yet."""
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from bson import ObjectId
from jwt.exceptions import InvalidTokenError

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException

ISSUER = "talentx"
AUDIENCE = "talentx-api"


def issue_access_token(user_id: ObjectId) -> tuple[str, int]:
    if not isinstance(user_id, ObjectId):
        raise ValueError("User id must be an ObjectId")
    settings = get_settings()
    now = datetime.now(timezone.utc)
    ttl = settings.access_token_expire_minutes * 60
    token = jwt.encode(
        {
            "sub": str(user_id),
            "iss": ISSUER,
            "aud": AUDIENCE,
            "iat": now,
            "nbf": now,
            "exp": now + timedelta(seconds=ttl),
            "jti": uuid4().hex,
            "typ": "access",
        },
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    return token, ttl


def decode_access_token(token: str) -> ObjectId:
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            audience=AUDIENCE,
            issuer=ISSUER,
            options={"require": ["sub", "exp", "iat", "nbf", "jti", "iss", "aud", "typ"]},
            leeway=5,
        )
        subject = payload["sub"]
        if payload.get("typ") != "access" or not isinstance(subject, str) or not ObjectId.is_valid(subject):
            raise UnauthorizedException("Invalid access token")
        return ObjectId(subject)
    except (InvalidTokenError, TypeError, KeyError, ValueError):
        raise UnauthorizedException("Invalid or expired access token") from None
