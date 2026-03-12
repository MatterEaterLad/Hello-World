import asyncio
import secrets
import time
from typing import Any, Dict, Optional, Set

from fastapi import WebSocket

from db import get_room_state, upsert_room_state


def new_room_id() -> str:
    return secrets.token_urlsafe(6)


def now_ms() -> int:
    return int(time.time() * 1000)


def default_player_state(name: str = "Guest") -> Dict[str, Any]:
    return {
        "name": name,
        "sheet": {
            "hp": 11,
            "hp_max": 11,
            "str": 2,
            "clever": 2,
            "luck": 2,
            "archetype": "wanderer",
            "concept": "",
            "appearance": "",
            "rumor": "",
            "vice": "",
            "fear": "",
            "promise": "",
        },
        "portrait_prompt": "",
        "portrait_url": "",
        "inventory": [],
        "spells": [],
        "journal": {
            "rumors": [],
            "main_quests": [],
            "side_quests": [],
            "completed_quests": [],
            "important_people": [],
            "notes": "",
        },
        "map": {
            "current_location": "Barrel Rider Tavern",
            "discovered_locations": ["Barrel Rider Tavern"],
        },
    }


def default_room_state(room_id: str) -> Dict[str, Any]:
    return {
        "room_id": room_id,
        "created_ms": now_ms(),
        "location": "Barrel Rider Tavern",
        "messages": [],
        "pending_roll": None,
        "players": {},
        "whispers": {},
        "world": {
            "mood": "warm",
            "rumors": [],
            "heat": 0,
            "important_people": [
                {
                    "name": "Old Greg",
                    "role": "Bartender",
                    "note": "Owner of the tavern. Knows more than he says.",
                }
            ],
        },
    }


def ensure_room_defaults(state: Dict[str, Any]) -> Dict[str, Any]:
    state.setdefault("room_id", "")
    state.setdefault("created_ms", now_ms())
    state.setdefault("location", "Barrel Rider Tavern")
    state.setdefault("messages", [])
    state.setdefault("pending_roll", None)
    state.setdefault("players", {})
    state.setdefault("whispers", {})
    state.setdefault(
        "world",
        {
            "mood": "warm",
            "rumors": [],
            "heat": 0,
            "important_people": [
                {
                    "name": "Old Greg",
                    "role": "Bartender",
                    "note": "Owner of the tavern. Knows more than he says.",
                }
            ],
        },
    )
    state["world"].setdefault("mood", "warm")
    state["world"].setdefault("rumors", [])
    state["world"].setdefault("heat", 0)
    state["world"].setdefault("important_people", [])
    return state


def ensure_player_defaults(player: Dict[str, Any]) -> Dict[str, Any]:
    player.setdefault("name", "Guest")

    sheet = player.setdefault("sheet", {})
    sheet.setdefault("hp", 11)
    sheet.setdefault("hp_max", 11)
    sheet.setdefault("str", 2)
    sheet.setdefault("clever", 2)
    sheet.setdefault("luck", 2)
    sheet.setdefault("archetype", "wanderer")
    sheet.setdefault("concept", "")
    sheet.setdefault("appearance", "")
    sheet.setdefault("rumor", "")
    sheet.setdefault("vice", "")
    sheet.setdefault("fear", "")
    sheet.setdefault("promise", "")

    player.setdefault("portrait_prompt", "")
    player.setdefault("portrait_url", "")
    player.setdefault("inventory", [])
    player.setdefault("spells", [])

    journal = player.setdefault("journal", {})
    journal.setdefault("rumors", [])
    journal.setdefault("main_quests", [])
    journal.setdefault("side_quests", [])
    journal.setdefault("completed_quests", [])
    journal.setdefault("important_people", [])
    journal.setdefault("notes", "")

    map_data = player.setdefault("map", {})
    map_data.setdefault("current_location", "Barrel Rider Tavern")
    map_data.setdefault("discovered_locations", ["Barrel Rider Tavern"])

    return player


class Room:
    def __init__(self, room_id: str, state: Dict[str, Any]):
        self.room_id = room_id
        self.state = ensure_room_defaults(state)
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
        else:
            state = ensure_room_defaults(state)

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
    state = ensure_room_defaults(state)

    msg = {
        "id": secrets.token_hex(8),
        "ts": now_ms(),
        "who": who,
        "kind": kind,
        "text": text,
    }

    state["messages"].append(msg)

    if len(state["messages"]) > 200:
        state["messages"] = state["messages"][-200:]

    return msg


def upsert_player(state: Dict[str, Any], player_id: str, name: str):
    state = ensure_room_defaults(state)

    if player_id not in state["players"]:
        state["players"][player_id] = default_player_state(name)
    else:
        state["players"][player_id]["name"] = name
        ensure_player_defaults(state["players"][player_id])


def get_player(state: Dict[str, Any], player_id: str) -> Optional[Dict[str, Any]]:
    state = ensure_room_defaults(state)
    player = state["players"].get(player_id)
    if player is not None:
        ensure_player_defaults(player)
    return player


def add_whisper(state: Dict[str, Any], to_player_id: str, who: str, text: str):
    state = ensure_room_defaults(state)

    inbox = state["whispers"].setdefault(to_player_id, [])
    inbox.append({
        "who": who,
        "text": text,
        "ts": now_ms(),
    })

    if len(inbox) > 50:
        del inbox[:-50]