"""Explicit, namespaced JSON cache on Redis DB 0. 

Do not cache passwords, OTPs, tokens, applicant PII or confidential
recruitment decisions. Callers are responsible for cache invalidation.
"""
import json
import re
from typing import Any

from app.database.redis import RedisManager, redis_manager

_SCOPE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class CacheService:
    def __init__(self, namespace: str, *, manager: RedisManager | None = None):
        if not _SCOPE.fullmatch(namespace):
            raise ValueError("Invalid cache namespace")
        self._namespace = namespace
        self._redis = manager or redis_manager

    def _key(self, key: str) -> str:
        if not _SCOPE.fullmatch(key):
            raise ValueError("Invalid cache key")
        return f"cache:{self._namespace}:{key}"

    async def get(self, key: str) -> Any | None:
        value = await self._redis.get(self._key(key))
        return None if value is None else json.loads(value)

    async def set(self, key: str, value: Any, *, ttl: int | None = None) -> bool:
        # Enforce JSON-only values, with a bounded payload size.
        payload = json.dumps(value, allow_nan=False, separators=(",", ":"))
        if len(payload.encode("utf-8")) > 64 * 1024:
            raise ValueError("Cache payload exceeds 64 KiB")
        return await self._redis.set(self._key(key), payload, ttl=ttl)

    async def delete(self, key: str) -> int:
        return await self._redis.delete(self._key(key))
