import random
import re
from typing import Dict, Any

VICES = [
    "Gambling (you can’t resist a wager)",
    "Drink (you chase the warmth too often)",
    "Vengeance (you keep a list)",
    "Gold (you always count the cost)",
    "Secrets (you hoard them like coins)",
    "Glory (you want to be remembered)",
]

FEARS = [
    "Being powerless (you hate being cornered)",
    "Being seen (you fear the spotlight)",
    "Losing someone (you cling too tight)",
    "Drowning in debt (you dread the numbers)",
    "The dark below (cellars, tunnels, depths)",
    "Authority (badges, titles, “orders”)",
]

PROMISES = [
    "Protect the weak (even when it costs you)",
    "Get rich or die trying",
    "Find the truth behind a personal mystery",
    "Earn redemption for an old mistake",
    "Never be controlled again",
    "Become a legend in the Barrel Rider Tavern",
]

ARCHETYPES = {
    "bruiser":   ["barbarian", "fighter", "brawler", "bruiser", "strong", "tough", "tank", "mercenary", "soldier"],
    "rogue":     ["rogue", "thief", "assassin", "sneak", "stealth", "shadow", "pickpocket", "scoundrel"],
    "scholar":   ["wizard", "mage", "scholar", "librarian", "alchemist", "inventor", "academic", "tactician"],
    "leader":    ["leader", "captain", "knight", "paladin", "guardian", "noble", "commander", "marshal"],
    "wanderer":  ["ranger", "hunter", "tracker", "wanderer", "scout", "nomad", "survival", "woods"],
    "trickster": ["bard", "trickster", "con", "conman", "charmer", "smooth", "silver tongue", "gambler"],
}

BASE = {"str": 2, "clever": 2, "luck": 2, "hp_max": 11}

ARCHETYPE_BOOSTS = {
    "bruiser":   {"str": +2, "clever": -1, "luck": 0,  "hp_max": +3},
    "rogue":     {"str": 0,  "clever": +1, "luck": +1, "hp_max": 0},
    "scholar":   {"str": -1, "clever": +3, "luck": 0,  "hp_max": -1},
    "leader":    {"str": +1, "clever": +1, "luck": +1, "hp_max": +1},
    "wanderer":  {"str": 0,  "clever": 0,  "luck": +2, "hp_max": +1},
    "trickster": {"str": -1, "clever": +1, "luck": +3, "hp_max": 0},
}

STARTING_ITEMS = {
    "bruiser": ["Iron Knuckles", "Barstool Splinter Club", "Heavy Cloak", "Tough Leather Gloves"],
    "rogue": ["Lockpicks", "Glass-Cutter", "Shadow Hood", "Coin Purse (Light)"],
    "scholar": ["Pocket Journal", "Ink Vial", "Strange Powder", "Cipher Ring"],
    "leader": ["Signet Token", "Clean Cloak", "Old Medal", "Whistle of Command"],
    "wanderer": ["Rope Coil", "Compass Chip", "Trail Rations", "Weatherproof Wrap"],
    "trickster": ["Loaded Dice", "Marked Cards", "Perfumed Note", "Mirror Shard"],
}

RUMORS = {
    "bruiser": [
        "They say you once won a brawl without throwing a punch.",
        "They say you can break a lock by glaring at it long enough.",
        "They say you’re the reason a gang stopped collecting debts… permanently."
    ],
    "rogue": [
        "They say you can lift a ring without the finger noticing.",
        "They say you slipped out of a sealed cell once—left the door locked behind you.",
        "They say your shadow doesn’t always match your movements."
    ],
    "scholar": [
        "They say you read a book that made you forget your own name for a day.",
        "They say you can hear lies like sour notes in a song.",
        "They say you’re hunting a sentence that was erased from history."
    ],
    "leader": [
        "They say strangers follow you into trouble without realizing it.",
        "They say you once talked down a swordfight with a single word.",
        "They say your name opens doors—sometimes the wrong ones."
    ],
    "wanderer": [
        "They say you never get lost—places get lost around you.",
        "They say you’ve slept under every roof from docks to ruins.",
        "They say the road recognizes you like an old friend."
    ],
    "trickster": [
        "They say luck follows you like a stray cat—until it bites.",
        "They say you can sell a lie so well it becomes true.",
        "They say you once cheated a cheater and got away smiling."
    ],
}

def _normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s\-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text

def _clamp(n: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, n))

def choose_archetype(concept: str, vice: str, fear: str, promise: str) -> str:
    text = _normalize(" ".join([concept, vice, fear, promise]))
    scores = {k: 0 for k in ARCHETYPES.keys()}

    for name, kws in ARCHETYPES.items():
        for kw in kws:
            if kw in text:
                scores[name] += 2

    if "gambl" in text or "dice" in text or "cards" in text:
        scores["trickster"] += 2
    if "secret" in text or "seen" in text or "shadow" in text:
        scores["rogue"] += 2
    if "truth" in text or "mystery" in text or "journal" in text:
        scores["scholar"] += 2
    if "protect" in text or "weak" in text or "command" in text:
        scores["leader"] += 2
    if "road" in text or "trail" in text or "lost" in text:
        scores["wanderer"] += 2
    if "venge" in text or "brawl" in text or "powerless" in text:
        scores["bruiser"] += 2

    return max(scores.items(), key=lambda kv: kv[1])[0]

def build_character(payload: Dict[str, Any]) -> Dict[str, Any]:
    name = (payload.get("name") or "Guest").strip()[:24]
    concept = (payload.get("concept") or "").strip()
    vice = (payload.get("vice") or "").strip()
    fear = (payload.get("fear") or "").strip()
    promise = (payload.get("promise") or "").strip()

    archetype = choose_archetype(concept, vice, fear, promise)

    stats = dict(BASE)
    boosts = ARCHETYPE_BOOSTS.get(archetype, {})
    for k, v in boosts.items():
        stats[k] = stats.get(k, 0) + v

    # light mods
    text = _normalize(" ".join([vice, fear, promise]))
    if "gold" in text:
        stats["luck"] += 1
    if "authority" in text:
        stats["clever"] += 1
    if "never be controlled" in text:
        stats["luck"] += 1

    stats["str"] = _clamp(int(stats["str"]), 1, 6)
    stats["clever"] = _clamp(int(stats["clever"]), 1, 6)
    stats["luck"] = _clamp(int(stats["luck"]), 1, 6)
    stats["hp_max"] = _clamp(int(stats["hp_max"]), 8, 18)

    item = random.choice(STARTING_ITEMS.get(archetype, ["Torch"]))
    rumor = random.choice(RUMORS.get(archetype, ["They say you have a story worth hearing."]))

    return {
        "name": name,
        "sheet": {
            "hp": stats["hp_max"],
            "hp_max": stats["hp_max"],
            "str": stats["str"],
            "clever": stats["clever"],
            "luck": stats["luck"],
            "archetype": archetype,
            "rumor": rumor,
            "vice": vice,
            "fear": fear,
            "promise": promise,
            "concept": concept,
        },
        "inventory": [item],
    }