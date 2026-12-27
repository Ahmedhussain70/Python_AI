from __future__ import annotations

import json
import logging
import time
from typing import Any

from redis.exceptions import RedisError

from app.infrastructure.cache.keys import cache_key
from app.infrastructure.cache.redis_client import RedisClientManager

logger = logging.getLogger(__name__)

_CACHE_VERSION_KEY = "accounting:cache_version"


class CacheService:
    """Redis-backed cache for structured API data, final answers, and conversation state."""

    def __init__(
        self,
        redis_manager: RedisClientManager,
        *,
        max_memory_entries: int = 1000,
    ) -> None:
        self._redis = redis_manager
        self._max_memory_entries = max(1, int(max_memory_entries))
        self._memory_conv_states: dict[str, tuple[float, str]] = {}
        self._memory_cache_version: int = 1

    def _prune_memory_states(self, now: float) -> None:
        expired = [k for k, (exp, _) in self._memory_conv_states.items() if now >= exp]
        for key in expired:
            self._memory_conv_states.pop(key, None)
        while len(self._memory_conv_states) > self._max_memory_entries:
            oldest_key = min(self._memory_conv_states, key=lambda k: self._memory_conv_states[k][0])
            self._memory_conv_states.pop(oldest_key, None)

    async def get_json(self, key: str) -> Any:
        try:
            client = await self._redis.get_client()
            value = await client.get(key)
            return json.loads(value) if value else None
        except (RedisError, OSError) as exc:
            logger.warning("Redis get_json failed for %s: %s", key, exc)
            return None

    async def set_json(self, key: str, value: Any, ttl: int) -> None:
        try:
            client = await self._redis.get_client()
            await client.set(key, json.dumps(value, ensure_ascii=False, default=str), ex=ttl)
        except (RedisError, OSError) as exc:
            logger.warning("Redis set_json failed for %s: %s", key, exc)

    async def get_cache_version(self) -> int:
        try:
            client = await self._redis.get_client()
            val = await client.get(_CACHE_VERSION_KEY)
            if val is None:
                return self._memory_cache_version
            return int(val)
        except (RedisError, OSError, ValueError) as exc:
            logger.warning("Redis get_cache_version failed: %s", exc)
            return self._memory_cache_version

    async def invalidate_accounting_cache(self) -> int:
        """Bump cache namespace version so stale accounting data and answers expire immediately."""
        self._memory_cache_version += 1
        try:
            client = await self._redis.get_client()
            new_ver = await client.incr(_CACHE_VERSION_KEY)
            self._memory_cache_version = int(new_ver)
            return self._memory_cache_version
        except (RedisError, OSError) as exc:
            logger.warning("Redis invalidate_accounting_cache fallback to memory version: %s", exc)
            return self._memory_cache_version

    async def get_answer_cache(self, structured_query: dict[str, Any]) -> dict[str, Any] | None:
        ver = await self.get_cache_version()
        key = cache_key(f"answer:v{ver}", structured_query)
        cached = await self.get_json(key)
        if not isinstance(cached, dict):
            return None
        # Guard against stale or malformed clarification payloads in answer cache
        if cached.get("status") == "needs_clarification" or cached.get("clarification_question"):
            return None
        if not cached.get("answer"):
            return None
        return cached

    async def set_answer_cache(
        self,
        structured_query: dict[str, Any],
        value: dict[str, Any],
        ttl: int,
    ) -> bool:
        if not isinstance(value, dict):
            return False
        # Never cache clarification responses as final accounting answers
        if value.get("status") not in (None, "ok") or value.get("clarification_question") or not value.get("answer"):
            return False
        ver = await self.get_cache_version()
        key = cache_key(f"answer:v{ver}", structured_query)
        await self.set_json(key, value, ttl)
        return True

    async def get_data_cache(self, tool_name: str, parameters: dict[str, Any] | None) -> Any:
        ver = await self.get_cache_version()
        key = cache_key(f"accounting-data:v{ver}", {"tool": tool_name, "parameters": parameters or {}})
        return await self.get_json(key)

    async def set_data_cache(
        self,
        tool_name: str,
        parameters: dict[str, Any] | None,
        value: Any,
        ttl: int,
    ) -> None:
        ver = await self.get_cache_version()
        key = cache_key(f"accounting-data:v{ver}", {"tool": tool_name, "parameters": parameters or {}})
        await self.set_json(key, value, ttl)

    @staticmethod
    def _conv_key(conversation_id: str) -> str:
        return f"conv_state:{conversation_id}"

    async def get_conversation_state(self, conversation_id: str) -> dict[str, Any] | None:
        key = self._conv_key(conversation_id)
        try:
            client = await self._redis.get_client()
            raw = await client.get(key)
            if raw:
                return json.loads(raw)
        except (RedisError, OSError) as exc:
            logger.warning("Redis get_conversation_state fallback for %s: %s", conversation_id, exc)

        entry = self._memory_conv_states.get(key)
        if entry:
            expires_at, raw = entry
            if time.time() < expires_at:
                return json.loads(raw)
            self._memory_conv_states.pop(key, None)
        return None

    async def save_conversation_state(
        self,
        conversation_id: str,
        state_dict: dict[str, Any],
        ttl: int,
    ) -> None:
        key = self._conv_key(conversation_id)
        serialized = json.dumps(state_dict, ensure_ascii=False, default=str)
        now = time.time()
        self._memory_conv_states[key] = (now + ttl, serialized)
        self._prune_memory_states(now)
        try:
            client = await self._redis.get_client()
            await client.set(key, serialized, ex=ttl)
        except (RedisError, OSError) as exc:
            logger.warning("Redis save_conversation_state fallback for %s: %s", conversation_id, exc)

    async def delete_conversation_state(self, conversation_id: str) -> None:
        key = self._conv_key(conversation_id)
        self._memory_conv_states.pop(key, None)
        try:
            client = await self._redis.get_client()
            await client.delete(key)
        except (RedisError, OSError) as exc:
            logger.warning("Redis delete_conversation_state fallback for %s: %s", conversation_id, exc)
