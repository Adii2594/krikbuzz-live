import asyncio
import json
import logging
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.core.database import SessionLocal
from app.models.ball import Ball
from app.models.match import Match
from app.services.scoreboard import ball_to_event
from app.services.ws_manager import ws_hub

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws")
async def match_websocket(
    websocket: WebSocket,
    matchId: str = Query(default="demo"),
    since: int = Query(default=0, ge=0),
):
    """
    Real-time match WebSocket endpoint: /ws?matchId=demo&since=0
    Guarantees:
    - Replays all missed balls strictly in ascending `seq` order after `since`.
    - Race-free transition from replay to live Redis Pub/Sub events (zero missed/duplicate balls).
    - Heartbeat ping/pong and clean disconnection handling.
    """
    await websocket.accept()

    # Validate match existence
    db = SessionLocal()
    try:
        match_exists = db.query(Match.id).filter(Match.id == matchId).first() is not None
        if not match_exists:
            await websocket.send_json({"type": "error", "detail": f"Match '{matchId}' not found."})
            await websocket.close(code=1008)
            return

        # 1. Register in buffering mode BEFORE querying missed balls
        conn = await ws_hub.register_buffering(matchId, websocket)
        conn.last_sent_seq = since

        # 2. Replay missed balls from PostgreSQL in ascending sequence order
        missed_balls = (
            db.query(Ball)
            .filter(Ball.match_id == matchId, Ball.seq > since)
            .order_by(Ball.seq.asc())
            .all()
        )
        replay_events = [ball_to_event(b).model_dump(mode="json") for b in missed_balls]
    finally:
        db.close()

    try:
        for ev in replay_events:
            await ws_hub.send_replay_ball(conn, ev)

        # 3. Flush any live Redis events that arrived during replay, then switch to live
        await ws_hub.finish_replay_and_go_live(conn)

        # Inform client that replay finished and live streaming is active
        async with conn.send_lock:
            await websocket.send_json(
                {
                    "type": "ready",
                    "match_id": matchId,
                    "last_seq": conn.last_sent_seq,
                    "replayed_count": len(replay_events),
                }
            )

        # 4. Keep connection open with heartbeat ping/pong handling
        while True:
            try:
                raw = await asyncio.wait_for(websocket.receive_text(), timeout=25.0)
                if raw == "ping":
                    async with conn.send_lock:
                        await websocket.send_json({"type": "pong"})
                    continue
                try:
                    msg = json.loads(raw)
                    if msg.get("type") == "ping":
                        async with conn.send_lock:
                            await websocket.send_json({"type": "pong"})
                except Exception:
                    pass
            except asyncio.TimeoutError:
                async with conn.send_lock:
                    await websocket.send_json({"type": "ping"})
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        logger.debug("WebSocket error for match %s: %s", matchId, exc)
    finally:
        await ws_hub.unregister(conn)
