"""Candidate-only identity and object boundaries independent of tenant roles."""
from bson import ObjectId

from app.core.exceptions import ForbiddenException, NotFoundException, UnauthorizedException
from app.security.jwt_manager import decode_access_claims


async def require_candidate(token, users):
    """Live identity check; API middleware additionally verifies Redis sessions."""
    owner, _, password_version = decode_access_claims(token)
    user = await users.by_id(owner)
    if user is None or user.get("is_active") is not True:
        raise UnauthorizedException()
    if user.get("password_version", 0) != password_version:
        raise UnauthorizedException()
    if (user.get("account_type") != "candidate" or user.get("email_verified") is not True
            or user.get("platform_role") is not None):
        raise ForbiddenException("Verified candidate account required")
    return owner


def candidate_owner_id(owner):
    # Reject dicts (including Mongo operators), None and unvalidated strings.
    if not isinstance(owner, ObjectId):
        raise ForbiddenException("Verified candidate identity required")
    return owner


def candidate_resource_id(value):
    if not isinstance(value, ObjectId):
        raise NotFoundException("Candidate resource not found")
    return value


def candidate_selector(owner, resource_id=None):
    query = {"candidate_id": candidate_owner_id(owner)}
    if resource_id is not None:
        query["_id"] = candidate_resource_id(resource_id)
    return query


def require_owned_record(record, owner, *, field="candidate_id"):
    candidate_owner_id(owner)
    if not isinstance(record, dict) or record.get(field) != owner:
        raise NotFoundException("Candidate resource not found")
    return record
