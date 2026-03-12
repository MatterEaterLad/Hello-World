import random
from typing import Dict, Any


RARITIES = ["basic", "uncommon", "rare", "legendary", "mythic"]

WEAPON_BASES = {
    "dagger": ["Dagger", "Knife", "Dirk", "Stiletto"],
    "sword": ["Sword", "Sabre", "Blade", "Longsword"],
    "club": ["Club", "Cudgel", "Mace", "Mauler"],
    "bow": ["Bow", "Longbow", "Recurve", "Huntsbow"],
    "wand": ["Wand", "Rod", "Focus", "Channeler"],
    "axe": ["Axe", "Hatchet", "Cleaver", "Splitblade"],
    "staff": ["Staff", "Quarterstaff", "Oakstaff", "Warstaff"],
}

ARMOR_BASES = {
    "armor": ["Coat", "Cloak", "Mantle", "Jerkin", "Raiment", "Vest"],
    "hood": ["Hood", "Cowl", "Veil", "Shroud"],
    "mail": ["Mail", "Hauberk", "Chainshirt"],
    "shield": ["Shield", "Buckler", "Wardplate"],
    "robes": ["Robes", "Vestments", "Wraps"],
}

BASIC_MATERIALS = [
    "Iron", "Steel", "Oak", "Leather", "Worn", "Plain", "Traveler's", "Common"
]

UNCOMMON_PREFIXES = [
    "Crowbite", "Duskworn", "Hunter's", "Grim", "Ashen", "Mire", "Barrow", "Thorn"
]

RARE_PREFIXES = [
    "Ashfang", "Moonthread", "Blackglass", "Emberwake", "Gravesong", "Stormvein", "Hollowfire"
]

LEGENDARY_PREFIXES = [
    "Widowmaker", "Kingshade", "Dawnreaper", "The Embercloak", "Saint's End", "Night Oath"
]

MYTHIC_PREFIXES = [
    "Star-Eater", "The Veil of Hollow Kings", "Godscar", "Worldrend", "The Last Lantern", "Heaven's Wound"
]

SUFFIXES = [
    "of Tern Hollow", "of the Old Road", "of Ashfall", "of Hollow Reed", "of Blackwater", "of the Lantern Keep"
]

WEAPON_DESCRIPTORS = [
    "balanced for quick strikes",
    "scarred by old tavern fights",
    "etched with a faded maker's mark",
    "heavier than it first appears",
    "worn smooth from long use",
]

ARMOR_DESCRIPTORS = [
    "stitched for hard travel",
    "smelling faintly of rain and hearthsmoke",
    "patched but dependable",
    "lined with old but careful craftsmanship",
    "built for weather more than war",
]


def pick_rarity() -> str:
    roll = random.random()
    if roll < 0.45:
        return "basic"
    if roll < 0.72:
        return "uncommon"
    if roll < 0.90:
        return "rare"
    if roll < 0.98:
        return "legendary"
    return "mythic"


def _pick_base(item_type: str, subtype: str) -> str:
    if item_type == "weapon":
        choices = WEAPON_BASES.get(subtype, ["Weapon"])
    else:
        choices = ARMOR_BASES.get(subtype, ARMOR_BASES.get("armor", ["Armor"]))
    return random.choice(choices)


def _make_name(item_type: str, subtype: str, rarity: str) -> str:
    base = _pick_base(item_type, subtype)

    if rarity == "basic":
        return f"{random.choice(BASIC_MATERIALS)} {base}"

    if rarity == "uncommon":
        return f"{random.choice(UNCOMMON_PREFIXES)} {base}"

    if rarity == "rare":
        return f"{random.choice(RARE_PREFIXES)} {base}"

    if rarity == "legendary":
        lead = random.choice(LEGENDARY_PREFIXES)
        if lead.startswith("The "):
            return lead
        return f"{lead} {random.choice(SUFFIXES)}"

    lead = random.choice(MYTHIC_PREFIXES)
    if lead.startswith("The "):
        return lead
    return f"{lead} {random.choice(SUFFIXES)}"


def _make_description(item_type: str, rarity: str) -> str:
    if item_type == "weapon":
        detail = random.choice(WEAPON_DESCRIPTORS)
    else:
        detail = random.choice(ARMOR_DESCRIPTORS)

    rarity_text = {
        "basic": "A simple piece of gear",
        "uncommon": "A better-than-average find",
        "rare": "A striking piece with real character",
        "legendary": "A famous relic whispered about in stories",
        "mythic": "An almost impossible treasure spoken of like a myth",
    }[rarity]

    return f"{rarity_text}, {detail}."


def generate_item(
    item_type: str,
    subtype: str,
    rarity: str = None,
    equipped: bool = False,
) -> Dict[str, Any]:
    rarity = rarity or pick_rarity()
    name = _make_name(item_type, subtype, rarity)
    description = _make_description(item_type, rarity)

    return {
        "name": name,
        "type": item_type,
        "rarity": rarity,
        "subtype": subtype,
        "description": description,
        "equipped": equipped,
    }


def generate_weapon(subtype: str = "dagger", rarity: str = None) -> Dict[str, Any]:
    return generate_item("weapon", subtype, rarity=rarity, equipped=False)


def generate_armor(subtype: str = "armor", rarity: str = None) -> Dict[str, Any]:
    return generate_item("armor", subtype, rarity=rarity, equipped=False)