import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Set

from fastapi import WebSocket

from app.core.redis_client import redis_manager

logger = logging.getLogger(__name__)


def match_channel(match_id: str) -> str:
    return f"krikbuzz:match:{match_id}:events"


@dataclass(eq=False)
class ClientConnection:
    websocket: WebSocket
    match_id: str
    buffering: bool = True
    pending_events: List[Dict[str, Any]] = field(default_factory=list)
    last_sent_seq: int = 0
    send_lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class RedisWebSocketHub:
    """
    Production-ready WebSocket fan-out hub backed by Redis Pub/Sub.
    Each backend worker maintains one Redis subscription per active match and
    broadcasts received events to all local WebSocket clients for that match.
    """

    def __init__(self):
        self._connections: Dict[str, Set[ClientConnection]] = {}
        self._subscriber_tasks: Dict[str, asyncio.Task] = {}
        self._lock = asyncio.Lock()

    async def publish_event(self, match_id: str, event: Dict[str, Any]) -> None:
        channel = match_channel(match_id)
        await redis_manager.publish_json(channel, event)

    async def register_buffering(self, match_id: str, websocket: WebSocket) -> ClientConnection:
        """
        Registers a client in buffering mode BEFORE running the DB replay query,
        ensuring zero missed or duplicated events during replay -> live transition.
        """
        conn = ClientConnection(websocket=websocket, match_id=match_id, buffering=True)
        async with self._lock:
            self._connections.setdefault(match_id, set()).add(conn)
            if match_id not in self._subscriber_tasks or self._subscriber_tasks[match_id].done():
                self._subscriber_tasks[match_id] = asyncio.create_task(
                    self._redis_subscriber_loop(match_id),
                    name=f"ws-redis-sub-{match_id}",
                )
        return conn

    async def send_replay_ball(self, conn: ClientConnection, ball_event: Dict[str, Any]) -> None:
        seq = int(ball_event.get("seq", 0))
        if seq <= conn.last_sent_seq:
            return
        async with conn.send_lock:
            await conn.websocket.send_json(ball_event)
            conn.last_sent_seq = seq

    async def finish_replay_and_go_live(self, conn: ClientConnection) -> None:
        """Flushes buffered live events strictly after last_sent_seq, then switches to live mode."""
        async with conn.send_lock:
            while conn.pending_events:
                batch = conn.pending_events[:]
                conn.pending_events.clear()
                for event in batch:
                    if event.get("type") == "ball":
                        seq = int(event.get("seq", 0))
                        if seq <= conn.last_sent_seq:
                            continue
                        conn.last_sent_seq = seq
                    await conn.websocket.send_json(event)
            conn.buffering = False

    async def unregister(self, conn: ClientConnection) -> None:
        async with self._lock:
            conns = self._connections.get(conn.match_id)
            if conns:
                conns.discard(conn)
                if not conns:
                    self._connections.pop(conn.match_id, None)
                    task = self._subscriber_tasks.pop(conn.match_id, None)
                    if task and not task.done():
                        task.cancel()

    def active_connections_count(self, match_id: str | None = None) -> int:
        if match_id is not None:
            return len(self._connections.get(match_id, set()))
        return sum(len(s) for s in self._connections.values())

    async def _deliver_to_client(self, conn: ClientConnection, event: Dict[str, Any]) -> bool:
        try:
            async with conn.send_lock:
                if conn.buffering:
                    conn.pending_events.append(event)
                    return True
                if event.get("type") == "ball":
                    seq = int(event.get("seq", 0))
                    if seq <= conn.last_sent_seq:
                        return True
                    conn.last_sent_seq = seq
                await conn.websocket.send_json(event)
                return True
        except Exception:
            return False

    async def _fan_out_event(self, match_id: str, event: Dict[str, Any]) -> None:
        conns = list(self._connections.get(match_id, set()))
        if not conns:
            return
        results = await asyncio.gather(
            *(self._deliver_to_client(c, event) for c in conns),
            return_exceptions=True,
        )
        dead: List[ClientConnection] = []
        for conn, ok in zip(conns, results):
            if ok is not True:
                dead.append(conn)
        if dead:
            async with self._lock:
                live_set = self._connections.get(match_id)
                if live_set:
                    for d in dead:
                        live_set.discard(d)

    async def _redis_subscriber_loop(self, match_id: str) -> None:
        channel = match_channel(match_id)
        pubsub = None
        try:
            if redis_manager.client is None:
                await redis_manager.connect()
            if redis_manager.client is None:
                logger.error("Redis client unavailable for subscriber %s", match_id)
                return
            pubsub = redis_manager.client.pubsub(ignore_subscribe_messages=True)
            await pubsub.subscribe(channel)
            logger.info("Subscribed to Redis Pub/Sub channel %s", channel)

            while True:
                try:
                    msg = await pubsub.get_message(ignore_subscribe_messages=True, timeout=0.5)
                    if msg and msg.get("type") == "message":
                        raw = msg.get("data")
                        if isinstance(raw, bytes):
                            raw = raw.decode("utf-8")
                        event = json.loads(raw) if isinstance(raw, str) else raw
                        await self._fan_out_event(match_id, event)
                    else:
                        await asyncio.sleep(0.01)
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    logger.warning("Error reading Redis Pub/Sub message for %s: %s", match_id, exc)
                    await asyncio.sleep(0.25)
        except asyncio.CancelledError:
            pass
        finally:
            if pubsub is not None:
                try:
                    await pubsub.unsubscribe(channel)
                    await pubsub.close()
                except Exception:
                    pass
            logger.info("Unsubscribed from Redis Pub/Sub channel %s", channel)

    async def shutdown(self) -> None:
        async with self._lock:
            tasks = list(self._subscriber_tasks.values())
            self._subscriber_tasks.clear()
            self._connections.clear()
        for t in tasks:
            t.cancel()
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)


ws_hub = RedisWebSocketHub()
