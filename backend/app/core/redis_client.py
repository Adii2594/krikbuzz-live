import asyncio
import json
import logging
import time
from typing import Any, AsyncIterator, Dict, Optional

import redis.asyncio as aioredis

from app.core.config import settings

logger = logging.getLogger(__name__)


class InMemoryPubSub:
    """Async Pub/Sub implementation used ONLY when Redis fallback is explicitly enabled."""

    def __init__(self, broker: "InMemoryRedisAdapter"):
        self._broker = broker
        self._queue: asyncio.Queue = asyncio.Queue()
        self._channels: set[str] = set()

    async def subscribe(self, *channels: str) -> None:
        for ch in channels:
            self._channels.add(ch)
            self._broker._subscribers.setdefault(ch, set()).add(self._queue)

    async def unsubscribe(self, *channels: str) -> None:
        targets = channels or tuple(self._channels)
        for ch in targets:
            self._channels.discard(ch)
            subs = self._broker._subscribers.get(ch)
            if subs:
                subs.discard(self._queue)
                if not subs:
                    self._broker._subscribers.pop(ch, None)

    async def close(self) -> None:
        await self.unsubscribe()

    async def listen(self) -> AsyncIterator[Dict[str, Any]]:
        while True:
            msg = await self._queue.get()
            yield msg

    async def get_message(self, ignore_subscribe_messages: bool = True, timeout: float = 0.1):
        try:
            return await asyncio.wait_for(self._queue.get(), timeout=timeout)
        except asyncio.TimeoutError:
            return None


class InMemoryRedisAdapter:
    """
    Minimal async Redis-compatible adapter for local offline development or unit tests
    when a Redis daemon is unavailable. Production always uses real Redis.
    """

    def __init__(self):
        self._kv: Dict[str, tuple[str, Optional[float]]] = {}
        self._zsets: Dict[str, Dict[str, float]] = {}
        self._subscribers: Dict[str, set[asyncio.Queue]] = {}
        self.is_fallback = True

    async def ping(self) -> bool:
        return True

    def _cleanup_key(self, key: str) -> None:
        entry = self._kv.get(key)
        if entry and entry[1] is not None and entry[1] <= time.time():
            self._kv.pop(key, None)

    async def get(self, key: str) -> Optional[str]:
        self._cleanup_key(key)
        entry = self._kv.get(key)
        return entry[0] if entry else None

    async def set(self, key: str, value: str, ex: Optional[int] = None) -> bool:
        exp = time.time() + ex if ex is not None else None
        self._kv[key] = (str(value), exp)
        return True

    async def delete(self, *keys: str) -> int:
        count = 0
        for key in keys:
            if key in self._kv:
                del self._kv[key]
                count += 1
            if key in self._zsets:
                del self._zsets[key]
                count += 1
        return count

    async def publish(self, channel: str, message: str) -> int:
        subs = list(self._subscribers.get(channel, set()))
        payload = {"type": "message", "channel": channel, "data": message}
        for q in subs:
            q.put_nowait(payload)
        return len(subs)

    def pubsub(self, ignore_subscribe_messages: bool = True) -> InMemoryPubSub:
        return InMemoryPubSub(self)

    async def zremrangebyscore(self, key: str, min_score: float, max_score: float) -> int:
        zset = self._zsets.get(key, {})
        to_remove = [m for m, s in zset.items() if min_score <= s <= max_score]
        for m in to_remove:
            del zset[m]
        return len(to_remove)

    async def zcard(self, key: str) -> int:
        return len(self._zsets.get(key, {}))

    async def zadd(self, key: str, mapping: Dict[str, float]) -> int:
        zset = self._zsets.setdefault(key, {})
        added = 0
        for member, score in mapping.items():
            if member not in zset:
                added += 1
            zset[str(member)] = float(score)
        return added

    async def expire(self, key: str, seconds: int) -> bool:
        if key in self._kv:
            val, _ = self._kv[key]
            self._kv[key] = (val, time.time() + seconds)
            return True
        return key in self._zsets

    async def aclose(self) -> None:
        return None


class RedisManager:
    """Manages Redis connection for Pub/Sub, rate limiting, and caching."""

    def __init__(self):
        self._client: Any = None
        self._backend: str = "uninitialized"

    async def connect(self) -> None:
        if self._client is not None:
            return
        try:
            client = aioredis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
                socket_connect_timeout=2,
            )
            await client.ping()
            self._client = client
            self._backend = "redis"
            logger.info("Connected to Redis at %s", settings.REDIS_URL)
        except Exception as exc:
            if settings.REDIS_ALLOW_FALLBACK:
                logger.warning(
                    "Redis unavailable (%s). Using in-memory fallback adapter because REDIS_ALLOW_FALLBACK=true.",
                    exc,
                )
                self._client = InMemoryRedisAdapter()
                self._backend = "memory_fallback"
            else:
                logger.error("Failed to connect to Redis at %s: %s", settings.REDIS_URL, exc)
                self._client = None
                self._backend = "disconnected"

    def set_client(self, client: Any, backend: str = "custom") -> None:
        """Allow tests to inject fakeredis or a mock Redis client cleanly."""
        self._client = client
        self._backend = backend

    @property
    def client(self) -> Any:
        return self._client

    @property
    def backend(self) -> str:
        return self._backend

    async def ping(self) -> bool:
        if self._client is None:
            return False
        try:
            return bool(await self._client.ping())
        except Exception:
            return False

    async def publish_json(self, channel: str, payload: Dict[str, Any]) -> int:
        if self._client is None:
            await self.connect()
        if self._client is None:
            logger.warning("Redis unavailable; cannot publish to %s", channel)
            return 0
        return int(await self._client.publish(channel, json.dumps(payload)))

    async def get_json(self, key: str) -> Optional[Any]:
        if self._client is None:
            return None
        try:
            raw = await self._client.get(key)
            return json.loads(raw) if raw else None
        except Exception:
            return None

    async def set_json(self, key: str, value: Any, ttl_seconds: int = 10) -> None:
        if self._client is None:
            return
        try:
            await self._client.set(key, json.dumps(value), ex=ttl_seconds)
        except Exception:
            pass

    async def delete(self, *keys: str) -> None:
        if self._client is None or not keys:
            return
        try:
            await self._client.delete(*keys)
        except Exception:
            pass

    async def close(self) -> None:
        if self._client is not None:
            try:
                await self._client.aclose()
            except Exception:
                pass
            self._client = None
            self._backend = "closed"


redis_manager = RedisManager()
