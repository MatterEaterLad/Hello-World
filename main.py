from unittest import result

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import random

from character_builder import build_character, VICES, FEARS, PROMISES
from db import init_db, upsert_room_state
from rooms import RoomManager, add_message, upsert_player, get_player, add_whisper
from dm_stub import dm_resolve
from loot_gen import generate_weapon, generate_armor

app = FastAPI()
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

rm = RoomManager()


# -----------------------------
# Request models
# -----------------------------
class JoinRoomRequest(BaseModel):
    player_id: str
    name: str = "Guest"


class SayRequest(BaseModel):
    player_id: str
    text: str


class DmRequest(BaseModel):
    player_id: str
    text: str


class RollRequest(BaseModel):
    player_id: str


class CharacterRequest(BaseModel):
    player_id: str
    name: str = "Guest"
    concept: str = ""
    vice: str = ""
    fear: str = ""
    promise: str = ""
    appearance: str = ""
    archetype: str = ""

class WhisperRequest(BaseModel):
    from_player_id: str
    to_player_name: str
    text: str


# -----------------------------
# Helpers
# -----------------------------
def ensure_room_state_defaults(room_state: dict) -> dict:
    room_state.setdefault("room_id", "")
    room_state.setdefault("location", "Barrel Rider Tavern")
    room_state.setdefault("messages", [])
    room_state.setdefault("players", {})
    room_state.setdefault("pending_roll", None)
    room_state.setdefault("whispers", {})
    return room_state


def ensure_player_defaults(player: dict) -> dict:
    player.setdefault("name", "Guest")
    player.setdefault("sheet", {})
    player.setdefault("inventory", [])
    player.setdefault("spells", [])
    player.setdefault("journal", {
        "quests": [],
        "rumors": [],
        "notes": "",
    })
    player.setdefault("map", {
        "current_location": "Barrel Rider Tavern",
        "discovered_locations": ["Barrel Rider Tavern"],
    })
    return player


def ensure_player_exists(room_state: dict, player_id: str, name: str = "Guest") -> dict:
    upsert_player(room_state, player_id, name)
    player = room_state["players"][player_id]
    return ensure_player_defaults(player)


# -----------------------------
# Startup
# -----------------------------
@app.on_event("startup")
def _startup():
    init_db()


# -----------------------------
# Pages
# -----------------------------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/r/{room_id}", response_class=HTMLResponse)
def room_page(room_id: str, request: Request):
    return templates.TemplateResponse("index.html", {"request": request, "room_id": room_id})


# -----------------------------
# Room routes
# -----------------------------
@app.post("/api/rooms")
def create_room():
    room = rm.create_room()
    room.state = ensure_room_state_defaults(room.state)
    upsert_room_state(room.room_id, room.state)
    return {"room_id": room.room_id}


@app.get("/api/rooms/{room_id}/state")
def room_state(room_id: str):
    room = rm.get_or_load(room_id)
    room.state = ensure_room_state_defaults(room.state)
    return room.state


@app.post("/api/rooms/{room_id}/join")
async def join_room(room_id: str, payload: JoinRoomRequest):
    room = rm.get_or_load(room_id)
    room.state = ensure_room_state_defaults(room.state)

    player_id = payload.player_id.strip()
    name = (payload.name or "Guest").strip()[:24] or "Guest"

    if not player_id:
        return JSONResponse({"error": "player_id required"}, status_code=400)

    async with room.lock:
        ensure_player_exists(room.state, player_id, name)
        add_message(room.state, "SYSTEM", "system", f"{name} joined the room.")
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True}


@app.post("/api/rooms/{room_id}/say")
async def say(room_id: str, payload: SayRequest):
    room = rm.get_or_load(room_id)
    room.state = ensure_room_state_defaults(room.state)

    player_id = payload.player_id.strip()
    text = (payload.text or "").strip()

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
async def dm(room_id: str, payload: DmRequest):
    room = rm.get_or_load(room_id)
    room.state = ensure_room_state_defaults(room.state)

    player_id = payload.player_id.strip()
    text = (payload.text or "").strip()

    if not player_id or not text:
        return JSONResponse({"error": "player_id and text required"}, status_code=400)

    async with room.lock:
        result = dm_resolve(room.state, player_id, text)

        if isinstance(result, dict) and result.get("kind") == "roll":
            room.state["pending_roll"] = {
                "player_id": player_id,
                "action": result.get("action", "generic"),
                "stat": result.get("stat", "clever"),
                "dc": int(result.get("dc", 12)),
                "reason": result.get("reason", "A challenge appears."),
            }

            add_message(room.state, "DM", "dm", "Roll required. Click ROLL.")

        else:
            text_out = result.get("text", "") if isinstance(result, dict) else str(result)
            if text_out:
                add_message(room.state, "DM", "dm", text_out)

        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True}


@app.post("/api/rooms/{room_id}/roll")
async def do_roll(room_id: str, payload: RollRequest):
    room = rm.get_or_load(room_id)
    room.state = ensure_room_state_defaults(room.state)

    player_id = payload.player_id.strip()

    if not player_id:
        return JSONResponse({"error": "player_id required"}, status_code=400)

    async with room.lock:
        pending = room.state.get("pending_roll")

        if not pending:
            return JSONResponse({"error": "No roll is pending."}, status_code=400)

        if pending.get("player_id") != player_id:
            return JSONResponse({"error": "This is not your roll."}, status_code=403)

        player = get_player(room.state, player_id)
        if not player:
            return JSONResponse({"error": "Player not found."}, status_code=404)

        player = ensure_player_defaults(player)

        sheet = player.get("sheet", {})
        action = pending.get("action", "generic")
        stat = pending.get("stat", "clever")
        dc = int(pending.get("dc", 12))
        reason = pending.get("reason", "A challenge appears.")

        modifier = int(sheet.get(stat, 0))
        d20 = random.randint(1, 20)
        total = d20 + modifier
        success = total >= dc

        player_name = player.get("name", "Someone")

        add_message(
            room.state,
            player_name,
            "player",
            f"(Roll) {stat.upper()} d20({d20}) + {modifier} = {total}"
        )

        if success:
            if action == "search":
                rumor = "You notice scratched wagon mud near the doorway—someone came in from the old mill road."
                player["journal"]["rumors"].append(rumor) if rumor not in player["journal"]["rumors"] else None
                add_message(room.state, "DM", "dm", f"Success. {reason} You uncover a clue: {rumor}")

            elif action == "social":
                quest = "Ask Mira Fen what was in the missing satchel"
                if quest not in player["journal"]["side_quests"]:
                    player["journal"]["side_quests"].append(quest)
                person_exists = any(
                    isinstance(p, dict) and p.get("name", "").lower() == "mira fen"
                    for p in player["journal"]["important_people"]
                )
                if not person_exists:
                    player["journal"]["important_people"].append({
                        "name": "Mira Fen",
                        "role": "Courier",
                        "note": "Seems worried about something more than a missing satchel."
                    })
                add_message(room.state, "DM", "dm", f"Success. {reason} Mira opens up a little. A new side quest is added.")

            elif action == "sneak":
                new_loc = "Cellar Door"
                if new_loc not in player["map"]["discovered_locations"]:
                    player["map"]["discovered_locations"].append(new_loc)
                player["map"]["current_location"] = new_loc
                room.state["location"] = new_loc
                add_message(room.state, "DM", "dm", f"Success. {reason} You slip unseen behind the tavern and discover the Cellar Door.")

            elif action == "force":
                loot = generate_weapon("club")
                already = any(
                    isinstance(i, dict) and i.get("name") == loot["name"]
                    for i in player["inventory"]
    )
                if not already:
                    player["inventory"].append(loot)
                add_message(
                    room.state,
                    "DM",
                    "dm",
                    f"Success. {reason} Behind the broken crate you find **{loot['name']}** ({loot['rarity'].title()})."
    )

            elif action == "fight":
                add_message(room.state, "DM", "dm", f"Success. {reason} You win the exchange and the room gives you a little more space.")

            else:
                add_message(room.state, "DM", "dm", f"Success. {reason}")

        else:
            if action == "search":
                add_message(room.state, "DM", "dm", f"Failure. {reason} You find nothing but spilled ale and old soot.")
            elif action == "social":
                add_message(room.state, "DM", "dm", f"Failure. {reason} They narrow their eyes and give away very little.")
            elif action == "sneak":
                room.state["world"]["heat"] = int(room.state["world"].get("heat", 0)) + 1
                add_message(room.state, "DM", "dm", f"Failure. {reason} A floorboard betrays you. The tavern's suspicion rises.")
            elif action == "force":
                add_message(room.state, "DM", "dm", f"Failure. {reason} You strain hard, but only manage to make noise.")
            elif action == "fight":
                current_hp = int(sheet.get("hp", 1))
                sheet["hp"] = max(0, current_hp - 1)
                add_message(room.state, "DM", "dm", f"Failure. {reason} You take a rough hit and lose 1 HP.")
            else:
                add_message(room.state, "DM", "dm", f"Failure. {reason}")

        room.state["pending_roll"] = None
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True, "success": success, "total": total}


# -----------------------------
# Character + metadata
# -----------------------------
@app.get("/api/meta/character_options")
def character_options():
    return {"vices": VICES, "fears": FEARS, "promises": PROMISES}


@app.post("/api/rooms/{room_id}/character")
async def set_character(room_id: str, payload: CharacterRequest):
    room = rm.get_or_load(room_id)
    room.state = ensure_room_state_defaults(room.state)

    player_id = payload.player_id.strip()
    if not player_id:
        return JSONResponse({"error": "player_id required"}, status_code=400)

    async with room.lock:
        char = build_character(payload.model_dump())

        player = ensure_player_exists(room.state, player_id, char["name"])
        player["name"] = char["name"]
        player["sheet"] = char.get("sheet", {})
        player["inventory"] = char.get("inventory", [])
        player["spells"] = char.get("spells", [])

        player["journal"] = {
    "rumors": [player["sheet"].get("rumor")] if player["sheet"].get("rumor") else [],
    "main_quests": char.get("main_quests", []),
    "side_quests": char.get("side_quests", []),
    "completed_quests": [],
    "important_people": [],
    "notes": "",
}
        player["portrait_prompt"] = char.get("portrait_prompt", "")
        player["portrait_url"] = char.get("portrait_url", "")
        player["map"] = {
            "current_location": room.state.get("location", "Barrel Rider Tavern"),
            "discovered_locations": [room.state.get("location", "Barrel Rider Tavern")],
        }

        add_message(room.state, "SYSTEM", "system", f"{char['name']} is now in the tavern.")
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True, "character": char}


# -----------------------------
# Whisper
# -----------------------------
@app.post("/api/rooms/{room_id}/whisper")
async def whisper(room_id: str, payload: WhisperRequest):
    room = rm.get_or_load(room_id)
    room.state = ensure_room_state_defaults(room.state)

    from_id = payload.from_player_id.strip()
    to_name = (payload.to_player_name or "").strip()
    text = (payload.text or "").strip()

    if not from_id or not to_name or not text:
        return JSONResponse(
            {"error": "from_player_id, to_player_name, text required"},
            status_code=400,
        )

    async with room.lock:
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

        room.state.setdefault("whispers", {})
        room.state["whispers"].setdefault(recipient_id, [])

        add_whisper(room.state, recipient_id, sender_name, text)
        upsert_room_state(room_id, room.state)

    await room.broadcast({"type": "state", "state": room.state})
    return {"ok": True}


# -----------------------------
# WebSocket
# -----------------------------
@app.websocket("/ws/{room_id}")
async def ws(room_id: str, ws: WebSocket):
    await ws.accept()
    room = rm.get_or_load(room_id)
    room.state = ensure_room_state_defaults(room.state)
    room.sockets.add(ws)

    await ws.send_json({"type": "state", "state": room.state})

    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        room.sockets.discard(ws)