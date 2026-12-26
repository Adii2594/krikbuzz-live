"""Replay and live delivery share one path: send every saved ball after `cursor`."""
import asyncio
import logging

import anyio
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from sqlalchemy import select

from app.api.matches import to_ball
from app.core.config import settings
from app.db.session import SessionLocal
from app.models import Ball, Match
from app.ws.hub import hub

router = APIRouter()
logger = logging.getLogger("uvicorn.error")
BATCH = 200


def latest_seq(match_id: str) -> int | None:
    with SessionLocal() as db:
        match = db.get(Match, match_id)
        return None if match is None else match.last_seq


def messages_after(match_id: str, cursor: int) -> list[dict]:
    query = (
        select(Ball)
        .where(Ball.match_id == match_id, Ball.seq > cursor)
        .order_by(Ball.seq)
        .limit(BATCH)
    )
    with SessionLocal() as db:
        return [
            {"type": "ball", "match_id": match_id, "seq": b.seq,
             "data": to_ball(b).model_dump(mode="json")}
            for b in db.scalars(query)
        ]


async def send_balls(socket: WebSocket, match_id: str, cursor: int, wake: asyncio.Event) -> None:
    while True:
        # Clear BEFORE reading: a ball saved during the read sets it again.
        wake.clear()
        while messages := await asyncio.to_thread(messages_after, match_id, cursor):
            for message in messages:
                await asyncio.wait_for(socket.send_json(message), timeout=10)
                cursor = message["seq"]
        try:
            await asyncio.wait_for(wake.wait(), timeout=5)  # 5s is only a safety net
        except TimeoutError:
            pass


async def wait_for_close(socket: WebSocket) -> None:
    while (await socket.receive())["type"] != "websocket.disconnect":
        pass


@router.websocket("/ws")
async def match_feed(
    socket: WebSocket,
    match_id: str = Query(alias="matchId"),
    since: str | None = Query(None),
) -> None:
    origin = socket.headers.get("origin")
    if origin and origin != settings.frontend_origin:
        await socket.close(code=1008)
        return
    await socket.accept()

    if since is not None and not (since.isdecimal() and len(since) < 16):
        await socket.close(code=4400, reason="since must be a whole number")
        return

    wake = hub.subscribe(match_id)  # subscribe first so nothing slips through
    try:
        last = await asyncio.to_thread(latest_seq, match_id)
        if last is None:
            await socket.close(code=4404, reason="Match not found")
            return
        # No `since` means live balls only.
        cursor = last if since is None else min(int(since), last)
        await socket.send_json({"type": "ready", "match_id": match_id, "since": cursor})
        logger.info("Fan joined %s from seq %s", match_id, cursor)

        async with anyio.create_task_group() as group:

            async def run_until_end(job, *args) -> None:
                try:
                    await job(*args)
                except (WebSocketDisconnect, RuntimeError, TimeoutError, OSError) as exc:
                    logger.info("Socket ended: %s", type(exc).__name__)
                group.cancel_scope.cancel()  # stop the other job too

            group.start_soon(run_until_end, send_balls, socket, match_id, cursor, wake)
            group.start_soon(run_until_end, wait_for_close, socket)
    except WebSocketDisconnect:
        pass
    finally:
        hub.unsubscribe(match_id, wake)
        logger.info("Fan left %s", match_id)
