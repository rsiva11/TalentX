"""Authorized read-only MCP metadata tools. No decrypted message body is returned."""
from json import dumps

from bson import ObjectId
from pymongo import AsyncMongoClient
from redis.asyncio import Redis
from app.mcp.security.authorization import authorize_metadata_read

from app.core.config import get_settings
from app.core.exceptions import TalentXException
from app.services.recruitment_email_service import RecruitmentEmailService


async def query_status(token, tenant_id, email_id):
    if not ObjectId.is_valid(tenant_id) or not ObjectId.is_valid(email_id):
        raise ValueError("Invalid identifiers")
    settings = get_settings()
    if not (settings.mcp_enabled and settings.mcp_email_enabled):
        raise RuntimeError("Email tools disabled")
    async with AsyncMongoClient(settings.mongodb_uri.get_secret_value(),
                                serverSelectionTimeoutMS=settings.mongodb_timeout_ms) as client:
        try:
            async with Redis.from_url(settings.redis_url.get_secret_value(),
                                      socket_timeout=settings.redis_socket_timeout) as redis:
                await authorize_metadata_read(client[settings.mongodb_database], redis, token, tenant_id)
            value = await RecruitmentEmailService(client[settings.mongodb_database]).get(
                token, ObjectId(tenant_id), ObjectId(email_id))
        except TalentXException:
            raise RuntimeError("Email metadata unavailable") from None
        return value.model_dump_json()


async def query_history(token, tenant_id, limit, offset):
    if not ObjectId.is_valid(tenant_id) or not 1 <= limit <= 100 or not 0 <= offset <= 10000:
        raise ValueError("Invalid history request")
    settings = get_settings()
    if not (settings.mcp_enabled and settings.mcp_email_enabled):
        raise RuntimeError("Email tools disabled")
    async with AsyncMongoClient(settings.mongodb_uri.get_secret_value(),
                                serverSelectionTimeoutMS=settings.mongodb_timeout_ms) as client:
        try:
            async with Redis.from_url(settings.redis_url.get_secret_value(),
                                      socket_timeout=settings.redis_socket_timeout) as redis:
                await authorize_metadata_read(client[settings.mongodb_database], redis, token, tenant_id)
            values = await RecruitmentEmailService(client[settings.mongodb_database]).history(
                token, ObjectId(tenant_id), limit, offset)
        except TalentXException:
            raise RuntimeError("Email metadata unavailable") from None
        return dumps([value.model_dump(mode="json") for value in values])
