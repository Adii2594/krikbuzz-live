import time
import uuid
from typing import Tuple

from app.core.config import settings
from app.core.redis_client import redis_manager


async def is_chat_rate_limited(user_id: str) -> Tuple[bool, float]:
    """Read-only check against the sliding-window counter in Redis."""
    max_msgs = settings.CHAT_RATE_LIMIT_MAX
    window = settings.CHAT_RATE_LIMIT_WINDOW_SECONDS
    now = time.time()
    window_start = now - window
    key = f"ratelimit:chat:{user_id}"

    if redis_manager.client is None:
        await redis_manager.connect()
    client = redis_manager.client
    if client is None:
        return False, 0.0

    await client.zremrangebyscore(key, 0, window_start)
    current_count = int(await client.zcard(key))
    if current_count >= max_msgs:
        return True, float(window)
    return False, 0.0


async def record_chat_message_attempt(user_id: str) -> None:
    """Records an accepted message timestamp in the Redis sliding-window sorted set."""
    window = settings.CHAT_RATE_LIMIT_WINDOW_SECONDS
    now = time.time()
    key = f"ratelimit:chat:{user_id}"

    if redis_manager.client is None:
        await redis_manager.connect()
    client = redis_manager.client
    if client is None:
        return

    member = f"{now:.6f}:{uuid.uuid4().hex[:8]}"
    await client.zadd(key, {member: now})
    await client.expire(key, window + 2)


async def check_chat_rate_limit(user_id: str, match_id: str) -> Tuple[bool, int, float]:
    """
    Sliding-window rate limiter backed by Redis sorted sets.
    Enforces max `CHAT_RATE_LIMIT_MAX` messages per `CHAT_RATE_LIMIT_WINDOW_SECONDS` per user.
    Returns (allowed, remaining, retry_after_seconds).
    """
    limited, retry_after = await is_chat_rate_limited(user_id)
    if limited:
        return False, 0, retry_after
    await record_chat_message_attempt(user_id)
    max_msgs = settings.CHAT_RATE_LIMIT_MAX
    key = f"ratelimit:chat:{user_id}"
    count = int(await redis_manager.client.zcard(key)) if redis_manager.client else 1
    return True, max(0, max_msgs - count), 0.0
