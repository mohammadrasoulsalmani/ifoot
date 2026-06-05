"""Simple rate limiter — Redis-backed with in-memory fallback."""

import time
from collections import defaultdict

from fastapi import Request, HTTPException

from app.core.redis import get_redis

_memory: dict[str, list[float]] = defaultdict(list)


async def check_rate_limit(request: Request, key_prefix: str, limit: int, window: int) -> None:
    client_ip = request.client.host if request.client else "unknown"
    key = f"rl:{key_prefix}:{client_ip}"

    redis = await get_redis()
    if redis:
        count = await redis.incr(key)
        if count == 1:
            await redis.expire(key, window)
        if count > limit:
            raise HTTPException(status_code=429, detail="Too many requests. Please try again later.")
        return

    now = time.time()
    hits = _memory[key]
    _memory[key] = [t for t in hits if now - t < window]
    if len(_memory[key]) >= limit:
        raise HTTPException(status_code=429, detail="Too many requests. Please try again later.")
    _memory[key].append(now)
