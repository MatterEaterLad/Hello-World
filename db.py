import json
import sqlite3
from typing import Any, Dict, Optional

DB_PATH = "tavern.db"

def _conn():
    return sqlite3.connect(DB_PATH)

def init_db():
    with _conn() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            room_id TEXT PRIMARY KEY,
            state_json TEXT NOT NULL
        )
        """)
        c.commit()

def get_room_state(room_id: str) -> Optional[Dict[str, Any]]:
    with _conn() as c:
        cur = c.execute("SELECT state_json FROM rooms WHERE room_id = ?", (room_id,))
        row = cur.fetchone()
        if not row:
            return None
        return json.loads(row[0])

def upsert_room_state(room_id: str, state: Dict[str, Any]) -> None:
    state_json = json.dumps(state)
    with _conn() as c:
        c.execute("""
        INSERT INTO rooms (room_id, state_json) VALUES (?, ?)
        ON CONFLICT(room_id) DO UPDATE SET state_json=excluded.state_json
        """, (room_id, state_json))
        c.commit()