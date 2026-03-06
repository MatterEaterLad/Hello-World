from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from character_builder import build_character, VICES, FEARS, PROMISES

from db import init_db, upsert_room_state
from rooms import RoomManager, add_message, upsert_player, get_player
from dm_stub import dm_resolve

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

rm = RoomManager()

@app.on_event("startup")
def _startup():
    init_db()

@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

@app.post("/api/rooms")
def create_room():
    room = rm.create_room()
    return {"room_id": room.room_id}

@app.get("/r/{room_id}", response_class=HTMLResponse)
def room_page(room_id: str, request: Request):
    # just render same page; client will connect to WS using room id
    return templates.TemplateResponse("index.html", {"request": request, "room_id": room_id})

@app.get("/api/rooms/{room_id}/state")
def room_state(room_id: str):
    room = rm.get_or_load(room_id)
    return room.state

@app.post("/api/rooms/{room_id}/join")
async def join_room(room_id: str, payload: dict):
    """
    payload: { player_id, name }
    """
    room = rm.get_or_load(room_id)
    player_id = payload.get("player_id")
    name = payload.get("name", "Guest").strip()[:24]

    if not player_id:
        return JSONResponse({"error": "player_id required"}, status_code=400)

    async with room.lock:
        upsert_player(room.state, player_id, name)
        add_message(room.state, "SYSTEM", "system", f"{name} joined the room.")
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True}

@app.post("/api/rooms/{room_id}/say")
async def say(room_id: str, payload: dict):
    """
    payload: { player_id, text }
    """
    room = rm.get_or_load(room_id)
    player_id = payload.get("player_id")
    text = (payload.get("text") or "").strip()

    if not player_id or not text:
        return JSONResponse({"error": "player_id and text required"}, status_code=400)

    async with room.lock:
        p = get_player(room.state, player_id)
        who = p["name"] if p else "Unknown"
        add_message(room.state, who, "player", text)
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True}

@app.post("/api/rooms/{room_id}/dm")
async def dm(room_id: str, payload: dict):
    """
    payload: { player_id, text }
    Server calls DM (later: AI) and applies structured updates.
    """
    room = rm.get_or_load(room_id)
    player_id = payload.get("player_id")
    text = (payload.get("text") or "").strip()
    if not player_id or not text:
        return JSONResponse({"error": "player_id and text required"}, status_code=400)

    async with room.lock:
        result = dm_resolve(room.state, player_id, text)
        # (future) apply structured updates here
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True, "result": result}

@app.websocket("/ws/{room_id}")
async def ws(room_id: str, ws: WebSocket):
    await ws.accept()
    room = rm.get_or_load(room_id)
    room.sockets.add(ws)

    # Send initial state immediately so UI updates right after connect/join
    await ws.send_json({"type": "state", "state": room.state})

    try:
        while True:
            # We don't require inbound WS messages yet, but this keeps connection alive
            await ws.receive_text()
    except WebSocketDisconnect:
        room.sockets.discard(ws)

@app.get("/api/meta/character_options")
def character_options():
    return {"vices": VICES, "fears": FEARS, "promises": PROMISES}

@app.post("/api/rooms/{room_id}/character")
async def set_character(room_id: str, payload: dict):
    """
    payload: { player_id, name, concept, vice, fear, promise }
    """
    room = rm.get_or_load(room_id)
    player_id = payload.get("player_id")
    if not player_id:
        return JSONResponse({"error": "player_id required"}, status_code=400)

    async with room.lock:
        char = build_character(payload)
        # Ensure player exists, then attach character
        upsert_player(room.state, player_id, char["name"])
        room.state["players"][player_id]["sheet"] = char["sheet"]
        room.state["players"][player_id]["inventory"] = char["inventory"]
        add_message(room.state, "SYSTEM", "system", f"{char['name']} is now in the tavern.")
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True, "character": char}

from rooms import RoomManager, add_message, upsert_player, get_player, add_whisper
@app.post("/api/rooms/{room_id}/whisper")
async def whisper(room_id: str, payload: dict):
    """
    payload: { from_player_id, to_player_name, text }
    """
    room = rm.get_or_load(room_id)
    from_id = payload.get("from_player_id")
    to_name = (payload.get("to_player_name") or "").strip()
    text = (payload.get("text") or "").strip()

    if not from_id or not to_name or not text:
        return JSONResponse(
            {"error": "from_player_id, to_player_name, text required"},
            status_code=400,
        )

    async with room.lock:
        # find recipient by name
        recipient_id = None
        for pid, p in (room.state.get("players") or {}).items():
            if (p.get("name") or "").lower() == to_name.lower():
                recipient_id = pid
                break

        if not recipient_id:
            return JSONResponse(
                {"error": f"No player named '{to_name}' in room."},
                status_code=404,
            )

        sender = get_player(room.state, from_id)
        sender_name = sender["name"] if sender else "Someone"

        add_whisper(room.state, recipient_id, sender_name, text)
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True}
import random