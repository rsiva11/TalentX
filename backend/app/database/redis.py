
"""TalentX asynchronous Redis database manager."""
 
import logging

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import get_settings


logger = logging.getLogger(__name__)


class RedisManager:
    """Manage asynchronous Redis connectivity."""

    def __init__(self) -> None:
        self._client: Redis | None = None

    async def connect(self) -> None:
        """Initialize Redis connection pool."""

        if self._client is not None:
            return

        settings = get_settings()

        client = Redis.from_url(
            settings.redis_url.get_secret_value(),
            encoding="utf-8",
            decode_responses=True,
            max_connections=settings.redis_max_connections,
            socket_timeout=settings.redis_socket_timeout,
            socket_connect_timeout=settings.redis_socket_timeout,
            health_check_interval=30,
        )

        try:
            await client.ping()

        except BaseException:
            await client.aclose()
            logger.error("Redis connection failed")
            raise

        self._client = client

        logger.info("Redis connected successfully")

    async def disconnect(self) -> None:
        """Close the Redis connection pool."""

        if self._client is not None:
            await self._client.aclose()
            self._client = None

            logger.info("Redis disconnected successfully")

    @property
    def client(self) -> Redis:
        """Return the initialized Redis client."""

        if self._client is None:
            raise RuntimeError(
                "Redis connection is not initialized"
            )

        return self._client

    def _build_key(self, key: str) -> str:
        """Generate a namespaced Redis key."""

        if not key:
            raise ValueError("Redis key cannot be empty")

        prefix = get_settings().redis_key_prefix

        return f"{prefix}:{key}"

    async def health_check(self) -> bool:
        """Check Redis availability."""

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
        """Store temporary data."""

        expiration = (
            get_settings().redis_cache_ttl
            if ttl is None
            else ttl
        )

        if expiration <= 0:
            raise ValueError("TTL must be greater than zero")

        return bool(
            await self.client.set(
                self._build_key(key),
                value,
                ex=expiration,
            )
        )

    async def get(self, key: str) -> str | None:
        """Retrieve temporary data."""

        return await self.client.get(
            self._build_key(key)
        )

    async def delete(self, key: str) -> int:
        """Delete temporary data."""

        return await self.client.delete(
            self._build_key(key)
        )

    async def exists(self, key: str) -> bool:
        """Check key availability."""

        return bool(
            await self.client.exists(
                self._build_key(key)
            )
        )

    async def ttl(self, key: str) -> int:
        """Return remaining expiration time."""

        return await self.client.ttl(
            self._build_key(key)
        )


redis_manager = RedisManager()
