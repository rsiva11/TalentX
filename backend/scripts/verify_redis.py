 
"""
TalentX Redis Verification Script.

Run from the backend directory:

    uv run python -m scripts.verify_redis
"""

import asyncio
from uuid import uuid4

from app.database.redis import redis_manager


async def verify_redis() -> None:
    """Verify Redis connectivity and cache operations."""

    test_key = f"verification:{uuid4().hex}"
    test_value = "TalentX Redis is working"

    print("=" * 50)
    print("TalentX Redis Verification")
    print("=" * 50)

    try:
        # Verify connection.
        await redis_manager.connect()

        assert await redis_manager.health_check(), (
            "Redis health check failed"
        )

        print("[PASS] Redis connection successful")

        # Verify SET operation.
        assert await redis_manager.set(
            test_key,
            test_value,
            ttl=60,
        ), "Redis SET operation failed"

        print("[PASS] Redis SET operation")

        # Verify GET operation.
        value = await redis_manager.get(test_key)

        assert value == test_value, (
            "Redis GET returned an unexpected value"
        )

        print("[PASS] Redis GET operation")

        # Verify EXISTS operation.
        assert await redis_manager.exists(test_key), (
            "Redis key does not exist"
        )

        print("[PASS] Redis EXISTS operation")

        # Verify TTL operation.
        remaining_ttl = await redis_manager.ttl(
            test_key
        )

        assert 0 < remaining_ttl <= 60, (
            "Redis TTL verification failed"
        )

        print(
            f"[PASS] Redis TTL: "
            f"{remaining_ttl} seconds"
        )

        # Verify DELETE operation.
        assert await redis_manager.delete(
            test_key
        ) == 1, "Redis DELETE operation failed"

        assert not await redis_manager.exists(
            test_key
        ), "Redis key was not deleted"

        print("[PASS] Redis DELETE operation")

        print("=" * 50)
        print("TalentX Redis verification successful.")
        print("=" * 50)

    except Exception as exc:
        print(f"[FAIL] Redis verification failed: {exc}")
        raise

    finally:
        await redis_manager.disconnect()


if __name__ == "__main__":
    asyncio.run(verify_redis())
