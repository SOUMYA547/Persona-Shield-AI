"""
Redis cache layer using redis.asyncio.
Provides typed get/set/delete with JSON serialization and TTL management.
"""
from __future__ import annotations

import json
from typing import Any

import redis.asyncio as aioredis
from redis.asyncio import Redis

from backend.config.settings import get_settings

settings = get_settings()

_redis_client: Redis | None = None


async def get_redis() -> Redis:
    global _redis_client
    if _redis_client is None:
        _redis_client = aioredis.from_url(
            str(settings.REDIS_URL),
            encoding="utf-8",
            decode_responses=True,
            max_connections=50,
        )
    return _redis_client


class CacheManager:
    """High-level cache operations with namespace support."""

    def __init__(self, namespace: str = "psx", default_ttl: int = 300):
        self.namespace = namespace
        self.default_ttl = default_ttl

    def _key(self, key: str) -> str:
        return f"{self.namespace}:{key}"

    async def get(self, key: str) -> Any | None:
        redis = await get_redis()
        raw = await redis.get(self._key(key))
        if raw is None:
            return None
        return json.loads(raw)

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        redis = await get_redis()
        await redis.setex(
            self._key(key),
            ttl or self.default_ttl,
            json.dumps(value, default=str),
        )

    async def delete(self, key: str) -> None:
        redis = await get_redis()
        await redis.delete(self._key(key))

    async def exists(self, key: str) -> bool:
        redis = await get_redis()
        return bool(await redis.exists(self._key(key)))

    async def invalidate_pattern(self, pattern: str) -> int:
        redis = await get_redis()
        keys = await redis.keys(self._key(pattern))
        if keys:
            return await redis.delete(*keys)
        return 0


# Singleton instances per domain
analysis_cache = CacheManager("psx:analysis", ttl=600)
model_cache = CacheManager("psx:model", ttl=3600)
rate_limit_cache = CacheManager("psx:ratelimit", ttl=60)
