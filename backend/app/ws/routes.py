from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.config import settings

router = APIRouter()


@router.websocket("/ws/matches/{match_id}")
async def match_socket(websocket: WebSocket, match_id: str):
    origin = websocket.headers.get("origin")
    if origin and origin != settings.frontend_origin:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    await websocket.send_json({"type": "connected", "match_id": match_id})
    try:
        while True:
            message = await websocket.receive_text()
            if "ping" in message:
                await websocket.send_json({"type": "pong", "match_id": match_id})
    except WebSocketDisconnect:
        pass