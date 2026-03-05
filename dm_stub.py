from typing import Any, Dict

from rooms import add_message

def dm_resolve(room_state: Dict[str, Any], player_id: str, raw_text: str) -> Dict[str, Any]:
    """
    Returns a structured result:
      - narration text (DM message)
      - optional updates applied to room_state
      - optional whisper (private message)
    """
    t = raw_text.strip().lower()

    # super simple intent rules (just to prove the loop)
    if "go " in t or "enter " in t:
        # naive: last word as destination
        dest = raw_text.strip().split()[-1]
        room_state["location"] = dest.title()
        narration = f"The air shifts as you head toward **{room_state['location']}**."
        add_message(room_state, "DM", "dm", narration)
        return {"narration": narration, "updates": [{"op": "set", "path": "location", "value": room_state["location"]}]}

    if "look" in t or "inspect" in t:
        narration = f"You’re at **{room_state['location']}**. The tavern’s warmth clings to your cloak."
        add_message(room_state, "DM", "dm", narration)
        return {"narration": narration, "updates": []}

    if "search" in t or "loot" in t or "pickpocket" in t:
        narration = "You rummage through shadows and pockets… and come up with something small but useful."
        add_message(room_state, "DM", "dm", narration)
        return {"narration": narration, "updates": []}

    # default: acknowledge and push narrative forward a hair
    narration = f"The DM considers: “{raw_text}”\nA candle sputters. Something in this tavern is listening."
    add_message(room_state, "DM", "dm", narration)
    return {"narration": narration, "updates": []}