from __future__ import annotations

import logging

import redis.asyncio as redis
from redis.exceptions import RedisError

logger = logging.getLogger(__name__)


class RedisClientManager:
    """Manages lifecycle of the shared async Redis client."""

    def __init__(self, redis_url: str) -> None:
        self._redis_url = redis_url
        self._client: redis.Redis | None = None

    async def startup(self) -> None:
        if self._client is None:
            self._client = redis.from_url(self._redis_url, decode_responses=True)

    async def get_client(self) -> redis.Redis:
        if self._client is None:
            await self.startup()
        assert self._client is not None
        return self._client

    async def close(self) -> None:
        if self._client is not None:
            try:
                await self._client.aclose()
            except (RedisError, OSError) as exc:
                logger.warning("Error closing Redis client: %s", exc)
            finally:
                self._client = None
