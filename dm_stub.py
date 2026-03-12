from typing import Dict, Any, Optional

from rooms import get_player


def _ensure_player_blocks(player: Dict[str, Any]) -> None:
    player.setdefault("inventory", [])
    player.setdefault("spells", [])
    player.setdefault("journal", {
        "rumors": [],
        "main_quests": [],
        "side_quests": [],
        "completed_quests": [],
        "important_people": [],
        "notes": "",
    })
    player.setdefault("map", {
        "current_location": "Barrel Rider Tavern",
        "discovered_locations": ["Barrel Rider Tavern"],
    })


def _add_unique(lst, value):
    if value not in lst:
        lst.append(value)


def _add_rumor(player: Dict[str, Any], text: str) -> None:
    _ensure_player_blocks(player)
    _add_unique(player["journal"]["rumors"], text)


def _add_main_quest(player: Dict[str, Any], text: str) -> None:
    _ensure_player_blocks(player)
    _add_unique(player["journal"]["main_quests"], text)


def _add_side_quest(player: Dict[str, Any], text: str) -> None:
    _ensure_player_blocks(player)
    _add_unique(player["journal"]["side_quests"], text)


def _complete_quest(player: Dict[str, Any], text: str) -> None:
    _ensure_player_blocks(player)

    if text in player["journal"]["main_quests"]:
        player["journal"]["main_quests"].remove(text)
    if text in player["journal"]["side_quests"]:
        player["journal"]["side_quests"].remove(text)

    _add_unique(player["journal"]["completed_quests"], text)


def _add_person(player: Dict[str, Any], name: str, role: str = "", note: str = "") -> None:
    _ensure_player_blocks(player)
    people = player["journal"]["important_people"]

    for person in people:
        if isinstance(person, dict) and person.get("name", "").lower() == name.lower():
            if role and not person.get("role"):
                person["role"] = role
            if note and not person.get("note"):
                person["note"] = note
            return

    people.append({
        "name": name,
        "role": role,
        "note": note,
    })


def _discover_location(player: Dict[str, Any], location: str) -> None:
    _ensure_player_blocks(player)
    player["map"]["current_location"] = location
    discovered = player["map"].setdefault("discovered_locations", [])
    if location not in discovered:
        discovered.append(location)


def _get_name(player: Optional[Dict[str, Any]]) -> str:
    if not player:
        return "Traveler"
    return player.get("name", "Traveler")


def dm_resolve(state: dict, player_id: str, text: str):
    t = (text or "").strip().lower()
    player = get_player(state, player_id)
    if player:
        _ensure_player_blocks(player)

    # Rumors / gossip
    if any(k in t for k in ["rumor", "rumours", "gossip", "listen", "eavesdrop"]):
        rumor = "A hooded rider was seen near the old mill road."
        if player:
            _add_rumor(player, rumor)
        return {
            "kind": "narrate",
            "text": (
                "The tavern hums with low voices. Between clinking mugs and crackling hearthwood, "
                f"you catch a rumor: **{rumor}**"
            ),
        }

    # Main quest
    if any(k in t for k in ["job", "work", "main quest", "bounty", "big task"]):
        quest = "Find the truth about the rider on the old mill road"
        if player:
            _add_main_quest(player, quest)
            _add_person(player, "Old Greg", "Bartender", "Seems to know more than he says.")
        return {
            "kind": "narrate",
            "text": (
                "Old Greg squints over the bar. **'If you're after real work, start with the rider on the old mill road.'**\n\n"
                "A main quest has been added to your journal."
            ),
        }

    # Side quest
    if any(k in t for k in ["small job", "side quest", "errand", "favor", "favour"]):
        quest = "Help Mira recover her missing satchel"
        if player:
            _add_side_quest(player, quest)
            _add_person(player, "Mira Fen", "Courier", "Nervous, sharp-eyed, missing a leather satchel.")
        return {
            "kind": "narrate",
            "text": (
                "A courier near the fire leans close. **'If you've got a spare hand, I lost my satchel outside town.'**\n\n"
                "A side quest has been added to your journal."
            ),
        }

    # Completing quest test hook
    if any(k in t for k in ["i finished the satchel job", "completed satchel", "returned the satchel"]):
        quest = "Help Mira recover her missing satchel"
        if player:
            _complete_quest(player, quest)
        return {
            "kind": "narrate",
            "text": "Mira exhales in relief as you return the satchel. The side quest is now marked completed.",
        }

    # Important people
    if any(k in t for k in ["talk to old greg", "bartender", "approach bar"]):
        if player:
            _add_person(player, "Old Greg", "Bartender", "Owner of the tavern. Watches everyone.")
            _discover_location(player, "Old Greg's Bar")
        state["location"] = "Old Greg's Bar"
        return {
            "kind": "narrate",
            "text": "You step up to the bar. Old Greg polishes a mug and studies you with the patience of someone who misses nothing.",
        }

    if any(k in t for k in ["talk to mira", "courier", "speak to courier"]):
        if player:
            _add_person(player, "Mira Fen", "Courier", "Quick, tense, and missing something important.")
        return {
            "kind": "narrate",
            "text": "Mira Fen glances over her shoulder before speaking. She seems like someone already tangled in trouble.",
        }

    # Map movement
    if any(k in t for k in ["go upstairs", "upstairs", "rent a room", "room upstairs"]):
        if player:
            _discover_location(player, "Upstairs Rooms")
        state["location"] = "Upstairs Rooms"
        return {
            "kind": "narrate",
            "text": "You head up the creaking stairs to the upstairs rooms.",
        }

    if any(k in t for k in ["go outside", "step outside", "leave tavern", "exit tavern"]):
        if player:
            _discover_location(player, "Tavern Front")
        state["location"] = "Tavern Front"
        return {
            "kind": "narrate",
            "text": "You push through the tavern door and step out into the cool night air.",
        }

    # Rolls
from typing import Dict, Any, Optional

from rooms import get_player


def _ensure_player_blocks(player: Dict[str, Any]) -> None:
    player.setdefault("inventory", [])
    player.setdefault("spells", [])
    player.setdefault("journal", {
        "rumors": [],
        "main_quests": [],
        "side_quests": [],
        "completed_quests": [],
        "important_people": [],
        "notes": "",
    })
    player.setdefault("map", {
        "current_location": "Barrel Rider Tavern",
        "discovered_locations": ["Barrel Rider Tavern"],
    })


def _add_unique(lst, value):
    if value not in lst:
        lst.append(value)


def _add_rumor(player: Dict[str, Any], text: str) -> None:
    _ensure_player_blocks(player)
    _add_unique(player["journal"]["rumors"], text)


def _add_main_quest(player: Dict[str, Any], text: str) -> None:
    _ensure_player_blocks(player)
    _add_unique(player["journal"]["main_quests"], text)


def _add_side_quest(player: Dict[str, Any], text: str) -> None:
    _ensure_player_blocks(player)
    _add_unique(player["journal"]["side_quests"], text)


def _complete_quest(player: Dict[str, Any], text: str) -> None:
    _ensure_player_blocks(player)

    if text in player["journal"]["main_quests"]:
        player["journal"]["main_quests"].remove(text)
    if text in player["journal"]["side_quests"]:
        player["journal"]["side_quests"].remove(text)

    _add_unique(player["journal"]["completed_quests"], text)


def _add_person(player: Dict[str, Any], name: str, role: str = "", note: str = "") -> None:
    _ensure_player_blocks(player)
    people = player["journal"]["important_people"]

    for person in people:
        if isinstance(person, dict) and person.get("name", "").lower() == name.lower():
            if role and not person.get("role"):
                person["role"] = role
            if note and not person.get("note"):
                person["note"] = note
            return

    people.append({
        "name": name,
        "role": role,
        "note": note,
    })


def _discover_location(player: Dict[str, Any], location: str) -> None:
    _ensure_player_blocks(player)
    player["map"]["current_location"] = location
    discovered = player["map"].setdefault("discovered_locations", [])
    if location not in discovered:
        discovered.append(location)


def _get_name(player: Optional[Dict[str, Any]]) -> str:
    if not player:
        return "Traveler"
    return player.get("name", "Traveler")


def dm_resolve(state: dict, player_id: str, text: str):
    t = (text or "").strip().lower()
    player = get_player(state, player_id)
    if player:
        _ensure_player_blocks(player)

    if any(k in t for k in ["rumor", "rumours", "gossip", "listen", "eavesdrop"]):
        rumor = "A hooded rider was seen near the old mill road."
        if player:
            _add_rumor(player, rumor)
        return {
            "kind": "narrate",
            "text": (
                "The tavern hums with low voices. Between clinking mugs and crackling hearthwood, "
                f"you catch a rumor: **{rumor}**"
            ),
        }

    if any(k in t for k in ["job", "work", "main quest", "bounty", "big task"]):
        quest = "Find the truth about the rider on the old mill road"
        if player:
            _add_main_quest(player, quest)
            _add_person(player, "Old Greg", "Bartender", "Seems to know more than he says.")
        return {
            "kind": "narrate",
            "text": (
                "Old Greg squints over the bar. **'If you're after real work, start with the rider on the old mill road.'**\n\n"
                "A main quest has been added to your journal."
            ),
        }

    if any(k in t for k in ["small job", "side quest", "errand", "favor", "favour"]):
        quest = "Help Mira recover her missing satchel"
        if player:
            _add_side_quest(player, quest)
            _add_person(player, "Mira Fen", "Courier", "Nervous, sharp-eyed, missing a leather satchel.")
        return {
            "kind": "narrate",
            "text": (
                "A courier near the fire leans close. **'If you've got a spare hand, I lost my satchel outside town.'**\n\n"
                "A side quest has been added to your journal."
            ),
        }

    if any(k in t for k in ["i finished the satchel job", "completed satchel", "returned the satchel"]):
        quest = "Help Mira recover her missing satchel"
        if player:
            _complete_quest(player, quest)
        return {
            "kind": "narrate",
            "text": "Mira exhales in relief as you return the satchel. The side quest is now marked completed.",
        }

    if any(k in t for k in ["talk to old greg", "bartender", "approach bar"]):
        if player:
            _add_person(player, "Old Greg", "Bartender", "Owner of the tavern. Watches everyone.")
            _discover_location(player, "Old Greg's Bar")
        state["location"] = "Old Greg's Bar"
        return {
            "kind": "narrate",
            "text": "You step up to the bar. Old Greg polishes a mug and studies you with the patience of someone who misses nothing.",
        }

    if any(k in t for k in ["talk to mira", "courier", "speak to courier"]):
        if player:
            _add_person(player, "Mira Fen", "Courier", "Quick, tense, and missing something important.")
        return {
            "kind": "narrate",
            "text": "Mira Fen glances over her shoulder before speaking. She seems like someone already tangled in trouble.",
        }

    if any(k in t for k in ["go upstairs", "upstairs", "rent a room", "room upstairs"]):
        if player:
            _discover_location(player, "Upstairs Rooms")
        state["location"] = "Upstairs Rooms"
        return {
            "kind": "narrate",
            "text": "You head up the creaking stairs to the upstairs rooms.",
        }

    if any(k in t for k in ["go outside", "step outside", "leave tavern", "exit tavern"]):
        if player:
            _discover_location(player, "Tavern Front")
        state["location"] = "Tavern Front"
        return {
            "kind": "narrate",
            "text": "You push through the tavern door and step out into the cool night air.",
        }

    if any(k in t for k in ["pick", "lock", "steal", "sneak", "pickpocket"]):
        return {
            "kind": "roll",
            "action": "sneak",
            "stat": "luck",
            "dc": 12,
            "reason": "You try to pull it off without being noticed.",
        }

    if any(k in t for k in ["search", "inspect", "investigate", "study", "read", "notice"]):
        return {
            "kind": "roll",
            "action": "search",
            "stat": "clever",
            "dc": 11,
            "reason": "You search for useful details.",
        }

    if any(k in t for k in ["convince", "persuade", "lie", "talk", "bluff", "charm", "haggle"]):
        return {
            "kind": "roll",
            "action": "social",
            "stat": "clever",
            "dc": 13,
            "reason": "You try to talk your way through it.",
        }

    if any(k in t for k in ["attack", "fight", "brawl", "punch", "kick", "smash"]):
        return {
            "kind": "roll",
            "action": "fight",
            "stat": "str",
            "dc": 12,
            "reason": "You throw yourself into the action.",
        }

    if any(k in t for k in ["climb", "force", "break", "lift", "push", "shove"]):
        return {
            "kind": "roll",
            "action": "force",
            "stat": "str",
            "dc": 11,
            "reason": "You rely on raw force.",
        }

    if any(k in t for k in ["drink", "ale", "beer", "mead"]):
        return {
            "kind": "narrate",
            "text": "Old Greg slides a drink your way. The tavern seems friendlier after the first swallow.",
        }

    if any(k in t for k in ["sit", "rest", "wait"]):
        return {
            "kind": "narrate",
            "text": "You settle in for a moment. The fire crackles. Dice click in the corner. Nothing stays quiet for long in this tavern.",
        }

    name = _get_name(player)
    return {
        "kind": "narrate",
        "text": (
            f"{name} speaks into the warm noise of the tavern: **{text}**.\n\n"
            "A few heads turn. Somewhere nearby, a chair scrapes across old wood."
        ),
    }

    # Default
    name = _get_name(player)
    return {
        "kind": "narrate",
        "text": (
            f"{name} speaks into the warm noise of the tavern: **{text}**.\n\n"
            "A few heads turn. Somewhere nearby, a chair scrapes across old wood."
        ),
    }