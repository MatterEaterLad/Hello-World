import asyncio
import secrets
import time
from typing import Any, Dict, Optional, Set

from fastapi import WebSocket

from db import get_room_state, upsert_room_state

def new_room_id() -> str:
    # short-ish, shareable
    return secrets.token_urlsafe(6)

def now_ms() -> int:
    return int(time.time() * 1000)

def default_room_state(room_id: str) -> Dict[str, Any]:
    return {
        "room_id": room_id,
        "created_ms": now_ms(),
        "location": "Barrel Rider Tavern",
        "messages": [],  # {id, ts, who, kind, text}
        "pending_roll": None,  # {player_id, stat, dc, reason}
        "players": {},   # player_id -> {name, sheet, inventory}
        "whispers": {},
        "world": {
            "mood": "warm",
            "rumors": [],
            "heat": 0
        }
        
    }

class Room:
    def __init__(self, room_id: str, state: Dict[str, Any]):
        self.room_id = room_id
        self.state = state
        self.sockets: Set[WebSocket] = set()
        self.lock = asyncio.Lock()

    async def broadcast(self, payload: Dict[str, Any]):
        dead = []
        for ws in list(self.sockets):
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.sockets.discard(ws)

class RoomManager:
    def __init__(self):
        self.rooms: Dict[str, Room] = {}

    def get_or_load(self, room_id: str) -> Room:
        if room_id in self.rooms:
            return self.rooms[room_id]

        state = get_room_state(room_id)
        if state is None:
            state = default_room_state(room_id)
            upsert_room_state(room_id, state)

        room = Room(room_id, state)
        self.rooms[room_id] = room
        return room

    def create_room(self) -> Room:
        room_id = new_room_id()
        state = default_room_state(room_id)
        upsert_room_state(room_id, state)
        room = Room(room_id, state)
        self.rooms[room_id] = room
        return room

def add_message(state: Dict[str, Any], who: str, kind: str, text: str) -> Dict[str, Any]:
    msg = {
        "id": secrets.token_hex(8),
        "ts": now_ms(),
        "who": who,
        "kind": kind,  # "player" | "dm" | "system"
        "text": text
    }
    state["messages"].append(msg)
    # keep last 200
    if len(state["messages"]) > 200:
        state["messages"] = state["messages"][-200:]
    return msg

def upsert_player(state: Dict[str, Any], player_id: str, name: str):
    if player_id not in state["players"]:
        state["players"][player_id] = {
            "name": name,
            "sheet": {
                "hp": 11,
                "hp_max": 11,
                "str": 2,
                "clever": 2,
                "luck": 2,
                "archetype": "wanderer",
                "rumor": "",
                "vice": "",
                "fear": "",
                "promise": ""
            },
            "inventory": []
        }
    else:
        state["players"][player_id]["name"] = name

def get_player(state: Dict[str, Any], player_id: str) -> Optional[Dict[str, Any]]:
    return state["players"].get(player_id)

def add_whisper(state: dict, to_player_id: str, who: str, text: str):
    state.setdefault("whispers", {})
    inbox = state["whispers"].setdefault(to_player_id, [])
    inbox.append({"who": who, "text": text})
    # keep it small
    if len(inbox) > 50:
        del inbox[:-50]