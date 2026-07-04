import json
from typing import Any, Optional

import redis.asyncio as redis

from app.config import get_settings

settings = get_settings()


class CacheService:
    def __init__(self):
        self._client: Optional[redis.Redis] = None

    def _get_client(self) -> redis.Redis:
        if self._client is None:
            self._client = redis.Redis(
                host=settings.redis_host,
                port=settings.redis_port,
                db=settings.redis_db,
                decode_responses=True,
            )
        return self._client

    async def get(self, key: str) -> Optional[Any]:
        try:
            client = self._get_client()
            value = await client.get(key)
            return json.loads(value) if value else None
        except Exception:
            return None

    async def set(self, key: str, value: Any, ttl: int = None):
        try:
            client = self._get_client()
            await client.set(key, json.dumps(value, default=str), ex=ttl or settings.cache_ttl_seconds)
        except Exception:
            pass

    async def delete(self, key: str):
        try:
            client = self._get_client()
            await client.delete(key)
        except Exception:
            pass

    async def delete_pattern(self, pattern: str):
        try:
            client = self._get_client()
            keys = [k async for k in client.scan_iter(match=pattern)]
            if keys:
                await client.delete(*keys)
        except Exception:
            pass


cache_service = CacheService()
