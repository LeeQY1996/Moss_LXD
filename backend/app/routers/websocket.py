import json
import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.services.websocket_manager import manager
from app.services.redis_pubsub import redis_pubsub
from app.utils.security import decode_access_token

router = APIRouter()

_main_loop = None

def _on_redis_message(data: dict):
    global _main_loop
    if _main_loop is None:
        try:
            _main_loop = asyncio.get_event_loop()
        except RuntimeError:
            return
    if _main_loop and _main_loop.is_running():
        asyncio.run_coroutine_threadsafe(manager.broadcast(data), _main_loop)

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    authenticated = False
    user_id = None
    try:
        raw = await websocket.receive_text()
        try:
            msg = json.loads(raw)
        except json.JSONDecodeError:
            await websocket.close()
            return

        if msg.get("type") != "auth":
            await websocket.send_json({"type": "auth_failed", "detail": "Authentication required"})
            await websocket.close()
            return

        token = msg.get("token", "").replace("Bearer ", "")
        payload = decode_access_token(token)
        if payload:
            authenticated = True
            user_id = payload.get("sub")
            manager.connect(websocket, user_id)
            await websocket.send_json({"type": "auth_success"})
        else:
            await websocket.send_json({"type": "auth_failed"})
            await websocket.close()
            return

        while True:
            raw = await websocket.receive_text()
            try:
                msg = json.loads(raw)
            except json.JSONDecodeError:
                continue

            msg_type = msg.get("type")

            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})

    except WebSocketDisconnect:
        if authenticated:
            manager.disconnect(websocket)
    except Exception:
        if authenticated:
            manager.disconnect(websocket)

redis_pubsub.subscribe(_on_redis_message)


def set_event_loop(loop):
    global _main_loop
    _main_loop = loop
