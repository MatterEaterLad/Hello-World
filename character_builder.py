import random
import re
from typing import Dict, Any, List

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
    "bruiser": ["barbarian", "fighter", "brawler", "bruiser", "strong", "tough", "tank", "mercenary", "soldier"],
    "rogue": ["rogue", "thief", "assassin", "sneak", "stealth", "shadow", "pickpocket", "scoundrel"],
    "scholar": ["wizard", "mage", "scholar", "librarian", "alchemist", "inventor", "academic", "tactician"],
    "leader": ["leader", "captain", "knight", "paladin", "guardian", "noble", "commander", "marshal"],
    "wanderer": ["ranger", "hunter", "tracker", "wanderer", "scout", "nomad", "survival", "woods"],
    "trickster": ["bard", "trickster", "con", "conman", "charmer", "smooth", "silver tongue", "gambler"],
}

BASE = {"str": 2, "clever": 2, "luck": 2, "hp_max": 11}

ARCHETYPE_BOOSTS = {
    "bruiser": {"str": +2, "clever": -1, "luck": 0, "hp_max": +3},
    "rogue": {"str": 0, "clever": +1, "luck": +1, "hp_max": 0},
    "scholar": {"str": -1, "clever": +3, "luck": 0, "hp_max": -1},
    "leader": {"str": +1, "clever": +1, "luck": +1, "hp_max": +1},
    "wanderer": {"str": 0, "clever": 0, "luck": +2, "hp_max": +1},
    "trickster": {"str": -1, "clever": +1, "luck": +3, "hp_max": 0},
}

RUMORS = {
    "bruiser": [
        "They say you once won a brawl without throwing a punch.",
        "They say you can break a lock by glaring at it long enough.",
        "They say you’re the reason a gang stopped collecting debts… permanently.",
    ],
    "rogue": [
        "They say you can lift a ring without the finger noticing.",
        "They say you slipped out of a sealed cell once—left the door locked behind you.",
        "They say your shadow doesn’t always match your movements.",
    ],
    "scholar": [
        "They say you read a book that made you forget your own name for a day.",
        "They say you can hear lies like sour notes in a song.",
        "They say you’re hunting a sentence that was erased from history.",
    ],
    "leader": [
        "They say strangers follow you into trouble without realizing it.",
        "They say you once talked down a swordfight with a single word.",
        "They say your name opens doors—sometimes the wrong ones.",
    ],
    "wanderer": [
        "They say you never get lost—places get lost around you.",
        "They say you’ve slept under every roof from docks to ruins.",
        "They say the road recognizes you like an old friend.",
    ],
    "trickster": [
        "They say luck follows you like a stray cat—until it bites.",
        "They say you can sell a lie so well it becomes true.",
        "They say you once cheated a cheater and got away smiling.",
    ],
}

STARTING_LOADOUTS = {
    "bruiser": {
        "weapon": ("Barroom Mauler", "club"),
        "armor": ("Thick Hide Coat", "armor"),
        "items": ["Tough Leather Gloves"],
        "consumables": ["Travel Rations"],
        "spells": [],
    },
    "rogue": {
        "weapon": ("Whisper Knife", "dagger"),
        "armor": ("Shadow Hood", "armor"),
        "items": ["Lockpicks", "Coin Purse (Light)"],
        "consumables": [],
        "spells": [],
    },
    "scholar": {
        "weapon": ("Inkbone Wand", "wand"),
        "armor": ("Dustcloak Robes", "armor"),
        "items": ["Pocket Journal", "Cipher Ring"],
        "consumables": ["Strange Powder"],
        "spells": ["Spark Script", "Whisper Flame", "Minor Veil"],
    },
    "leader": {
        "weapon": ("Marshal’s Blade", "sword"),
        "armor": ("Clean Cloak", "armor"),
        "items": ["Old Medal", "Whistle of Command"],
        "consumables": [],
        "spells": [],
    },
    "wanderer": {
        "weapon": ("Trailhook Bow", "bow"),
        "armor": ("Weatherproof Wrap", "armor"),
        "items": ["Rope Coil", "Compass Chip"],
        "consumables": ["Trail Rations"],
        "spells": [],
    },
    "trickster": {
        "weapon": ("Smilethin Dirk", "dagger"),
        "armor": ("Velvet Roadcoat", "armor"),
        "items": ["Loaded Dice", "Marked Cards", "Mirror Shard"],
        "consumables": [],
        "spells": ["Silver Tongue Echo"],
    },
}


def _normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9\s\-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def _clamp(n: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, n))


def choose_archetype(concept: str, vice: str, fear: str, promise: str, chosen_class: str = "") -> str:
    chosen_class = _normalize(chosen_class)
    if chosen_class in ARCHETYPES:
        return chosen_class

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


def make_item(
    name: str,
    item_type: str,
    rarity: str = "basic",
    subtype: str = "",
    description: str = "",
    equipped: bool = False,
) -> Dict[str, Any]:
    return {
        "name": name,
        "type": item_type,
        "rarity": rarity,
        "subtype": subtype,
        "description": description,
        "equipped": equipped,
    }


def make_spell(name: str, level: int = 1, school: str = "arcane", description: str = "") -> Dict[str, Any]:
    return {
        "name": name,
        "level": level,
        "school": school,
        "description": description,
    }


def starter_inventory_for(archetype: str) -> List[Dict[str, Any]]:
    loadout = STARTING_LOADOUTS.get(archetype, STARTING_LOADOUTS["wanderer"])
    weapon_name, weapon_subtype = loadout["weapon"]
    armor_name, armor_subtype = loadout["armor"]

    inventory: List[Dict[str, Any]] = [
        make_item(
            name=weapon_name,
            item_type="weapon",
            rarity="basic",
            subtype=weapon_subtype,
            description=f"A starting {weapon_subtype} suited to a {archetype}.",
            equipped=True,
        ),
        make_item(
            name=armor_name,
            item_type="armor",
            rarity="basic",
            subtype=armor_subtype,
            description=f"Starter protection worn by a {archetype}.",
            equipped=True,
        ),
    ]

    for item_name in loadout.get("items", []):
        inventory.append(
            make_item(
                name=item_name,
                item_type="item",
                rarity="basic",
                description="A useful personal item.",
            )
        )

    for item_name in loadout.get("consumables", []):
        inventory.append(
            make_item(
                name=item_name,
                item_type="consumable",
                rarity="basic",
                description="Consumed when used.",
            )
        )

    return inventory


def starter_spells_for(archetype: str) -> List[Dict[str, Any]]:
    loadout = STARTING_LOADOUTS.get(archetype, {})
    spells = []

    for spell_name in loadout.get("spells", []):
        spells.append(
            make_spell(
                name=spell_name,
                level=1,
                school="arcane" if archetype == "scholar" else "trickery",
                description=f"A starting spell known by a {archetype}.",
            )
        )

    return spells


def build_character(payload: Dict[str, Any]) -> Dict[str, Any]:
    name = (payload.get("name") or "Guest").strip()[:24]
    concept = (payload.get("concept") or "").strip()
    vice = (payload.get("vice") or "").strip()
    fear = (payload.get("fear") or "").strip()
    promise = (payload.get("promise") or "").strip()
    appearance = (payload.get("appearance") or "").strip()
    chosen_class = (payload.get("archetype") or "").strip()

    archetype = choose_archetype(concept, vice, fear, promise, chosen_class)

    stats = dict(BASE)
    boosts = ARCHETYPE_BOOSTS.get(archetype, {})
    for k, v in boosts.items():
        stats[k] = stats.get(k, 0) + v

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

    rumor = random.choice(RUMORS.get(archetype, ["They say you have a story worth hearing."]))
    inventory = starter_inventory_for(archetype)
    spells = starter_spells_for(archetype)

    portrait_prompt = (
        f"Fantasy tavern character portrait of {name}, a {archetype}. "
        f"Appearance: {appearance or concept or 'mysterious traveler in a warm tavern setting'}. "
        f"Cinematic fantasy art, detailed face, rich tavern lighting, character portrait."
    )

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
            "appearance": appearance,
        },
        "inventory": inventory,
        "spells": spells,
        "portrait_prompt": portrait_prompt,
        "portrait_url": "",
    }