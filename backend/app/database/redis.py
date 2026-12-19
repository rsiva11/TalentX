
"""
TalentX Redis Database Manager.

Responsibilities:
- Asynchronous Redis connection management
- Connection pooling
- Health monitoring
- Cache management
- Key expiration
- Graceful connection shutdown
"""

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from redis.asyncio import Redis
from redis.exceptions import RedisError


# Load backend environment variables.
BASE_DIR = Path(__file__).resolve().parents[2]

load_dotenv(BASE_DIR / ".env")

logger = logging.getLogger(__name__)


class RedisManager:
    """Manage TalentX asynchronous Redis connections."""

    def __init__(self) -> None:
        self._client: Redis | None = None

        self.redis_url = os.getenv(
            "REDIS_URL",
            "redis://127.0.0.1:6379/0",
        )

        self.max_connections = int(
            os.getenv("REDIS_MAX_CONNECTIONS", "50")
        )

        self.socket_timeout = float(
            os.getenv("REDIS_SOCKET_TIMEOUT", "5")
        )

        self.cache_ttl = int(
            os.getenv("REDIS_CACHE_TTL", "3600")
        )

        self.key_prefix = os.getenv(
            "REDIS_KEY_PREFIX", "talentx"
        )

    async def connect(self) -> None:
        """Initialize the Redis connection pool."""

        if self._client is not None:
            return

        client = Redis.from_url(
            self.redis_url,
            encoding="utf-8",
            decode_responses=True,
            max_connections=self.max_connections,
            socket_timeout=self.socket_timeout,
            socket_connect_timeout=self.socket_timeout,
            health_check_interval=30,
        )

        try:
            await client.ping()

        except BaseException:
            await client.aclose()
            logger.exception("Redis connection failed")
            raise

        self._client = client

        logger.info("Redis connected successfully")

    async def disconnect(self) -> None:
        """Close the Redis connection pool."""

        if self._client is not None:
            await self._client.aclose()
            self._client = None

            logger.info(
                "Redis disconnected successfully"
            )

    @property
    def client(self) -> Redis:
        """Return the active Redis client."""

        if self._client is None:
            raise RuntimeError(
                "Redis connection is not initialized."
            )

        return self._client

    def _build_key(self, key: str) -> str:
        """Generate a TalentX namespaced Redis key."""

        if not key:
            raise ValueError("Redis key cannot be empty")

        return f"{self.key_prefix}:{key}"

    async def health_check(self) -> bool:
        """Check Redis server availability."""

        try:
            return bool(await self.client.ping())

        except (RedisError, RuntimeError):
            return False

    async def set(
        self,
        key: str,
        value: str,
        ttl: int | None = None,
    ) -> bool:
        """Store a value with an expiration time."""

        expiration = (
            self.cache_ttl if ttl is None else ttl
        )

        if expiration <= 0:
            raise ValueError(
                "TTL must be greater than zero"
            )

        return bool(
            await self.client.set(
                self._build_key(key),
                value,
                ex=expiration,
            )
        )

    async def get(self, key: str) -> str | None:
        """Retrieve a stored value."""

        return await self.client.get(
            self._build_key(key)
        )

    async def delete(self, key: str) -> int:
        """Delete a stored value."""

        return await self.client.delete(
            self._build_key(key)
        )

    async def exists(self, key: str) -> bool:
        """Check whether a key exists."""

        return bool(
            await self.client.exists(
                self._build_key(key)
            )
        )

    async def ttl(self, key: str) -> int:
        """Return the remaining key lifetime."""

        return await self.client.ttl(
            self._build_key(key)
        )


# Shared Redis manager instance.
redis_manager = RedisManager()
