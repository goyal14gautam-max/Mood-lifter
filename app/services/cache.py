from __future__ import annotations

import json
from typing import Any

import redis.asyncio as redis

from app.core.config import get_settings

settings = get_settings()


class CacheService:
    def __init__(self) -> None:
        self._client: redis.Redis | None = None

    async def client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.from_url(settings.redis_url, decode_responses=True)
        return self._client

    async def get_json(self, key: str) -> Any | None:
        try:
            client = await self.client()
            val = await client.get(key)
            return json.loads(val) if val else None
        except Exception:
            return None

    async def set_json(self, key: str, value: Any, ttl_seconds: int) -> None:
        try:
            client = await self.client()
            await client.set(key, json.dumps(value), ex=ttl_seconds)
        except Exception:
            return


cache_service = CacheService()
