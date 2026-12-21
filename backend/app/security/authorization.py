"""Authorization must be based on verified database permissions."""
from app.core.exceptions import ForbiddenException
from app.schemas.auth_schema import CurrentUserResponse


def require_role(user: CurrentUserResponse, allowed_roles: frozenset[str]) -> None:
    if not allowed_roles or user.role not in allowed_roles:
        raise ForbiddenException()
