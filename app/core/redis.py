import json
from typing import Any

import redis.asyncio as aioredis

from app.core.config import get_settings

_redis: aioredis.Redis | None = None


async def get_redis() -> aioredis.Redis | None:
    global _redis
    if _redis is not None:
        return _redis
    try:
        settings = get_settings()
        client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        await client.ping()
        _redis = client
        return _redis
    except Exception:
        return None


async def close_redis() -> None:
    global _redis
    if _redis:
        await _redis.close()
        _redis = None


async def cache_get(key: str) -> Any | None:
    client = await get_redis()
    if not client:
        return None
    data = await client.get(key)
    if data:
        return json.loads(data)
    return None


async def cache_set(key: str, value: Any, ttl: int = 300) -> None:
    client = await get_redis()
    if not client:
        return
    await client.set(key, json.dumps(value), ex=ttl)


async def cache_delete(key: str) -> None:
    client = await get_redis()
    if not client:
        return
    await client.delete(key)


def leaderboard_cache_key(stage_id: str) -> str:
    return f"leaderboard:stage:{stage_id}"
