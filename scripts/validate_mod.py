#!/usr/bin/env python3
"""Validate the Alder Weir mod pack.

Standard library only. Run from anywhere:

    python3 scripts/validate_mod.py [--root PATH]

Exit status 0 means every check passed. Exit status 1 means at least one
error was found; each error is printed on its own line prefixed with the
file it concerns. The checks are grouped into functions that each return a
list of error strings so the unit tests can call them one at a time.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, Iterable, List, Set, Tuple

# --------------------------------------------------------------------------
# Allow-lists: SRD 5.2.1 names this mod may use. A name not on these lists is
# an error until someone verifies it is in the SRD and adds it here.
# --------------------------------------------------------------------------

SRD_MONSTERS: Set[str] = {
    "Acolyte", "Animated Armor", "Bandit", "Bandit Captain", "Berserker",
    "Commoner", "Cultist", "Cult Fanatic", "Dire Wolf", "Druid", "Gargoyle",
    "Giant Rat", "Goblin Boss", "Goblin Minion", "Goblin Warrior", "Guard",
    "Guard Captain", "Helmed Horror", "Hobgoblin Captain", "Hobgoblin Warrior",
    "Knight", "Mage", "Mage Apprentice", "Noble", "Pirate", "Pirate Captain",
    "Priest", "Priest Acolyte", "Scout", "Shadow", "Skeleton", "Specter", "Spy",
    "Stirge", "Swarm of Rats", "Thug", "Tough", "Tough Boss", "Veteran",
    "Warrior Infantry", "Warrior Veteran", "Wolf", "Worg", "Zombie",
}

SRD_XP_BY_CR: Dict[str, int] = {
    "0": 10, "1/8": 25, "1/4": 50, "1/2": 100, "1": 200, "2": 450, "3": 700,
    "4": 1100, "5": 1800, "6": 2300, "7": 2900, "8": 3900,
}

SRD_DAMAGE_TYPES: Set[str] = {
    "Acid", "Bludgeoning", "Cold", "Fire", "Force", "Lightning", "Necrotic",
    "Piercing", "Poison", "Psychic", "Radiant", "Slashing", "Thunder",
}

SRD_CONDITIONS: Set[str] = {
    "Blinded", "Charmed", "Deafened", "Exhaustion", "Frightened", "Grappled",
    "Incapacitated", "Invisible", "Paralyzed", "Petrified", "Poisoned", "Prone",
    "Restrained", "Stunned", "Unconscious",
}

SRD_ABILITIES: Set[str] = {
    "Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma",
}

SRD_SKILLS: Set[str] = {
    "Acrobatics", "Animal Handling", "Arcana", "Athletics", "Deception",
    "History", "Insight", "Intimidation", "Investigation", "Medicine", "Nature",
    "Perception", "Performance", "Persuasion", "Religion", "Sleight of Hand",
    "Stealth", "Survival", "Thieves' Tools",
}

SRD_SPECIES: Set[str] = {"Dragonborn", "Dwarf", "Elf", "Gnome", "Goliath", "Halfling", "Human", "Orc", "Tiefling"}
SRD_CLASSES: Dict[str, Set[str]] = {
    "Barbarian": {"Path of the Berserker"},
    "Bard": {"College of Lore"},
    "Cleric": {"Life Domain"},
    "Druid": {"Circle of the Land"},
    "Fighter": {"Champion"},
    "Monk": {"Warrior of the Open Hand"},
    "Paladin": {"Oath of Devotion"},
    "Ranger": {"Hunter"},
    "Rogue": {"Thief"},
    "Sorcerer": {"Draconic Sorcery"},
    "Warlock": {"Fiend Patron"},
    "Wizard": {"Evoker"},
}
SRD_BACKGROUNDS: Set[str] = {"Acolyte", "Criminal", "Sage", "Soldier"}

SRD_SPELLS: Set[str] = {
    "Aid", "Bless", "Comprehend Languages", "Cure Wounds", "Darkvision",
    "Detect Magic", "Feather Fall", "Fire Bolt", "Guidance", "Guiding Bolt",
    "Healing Word", "Lesser Restoration", "Light", "Mage Hand", "Magic Missile",
    "Misty Step", "Prestidigitation", "Sacred Flame", "Shatter", "Shield",
    "Shield of Faith", "Spiritual Weapon", "Thaumaturgy",
}

SRD_ITEMS: Set[str] = {
    # weapons and armor
    "Dagger", "Shortsword", "Longsword", "Spear", "Javelin", "Mace", "Scimitar",
    "Greataxe", "Quarterstaff", "Warhammer", "Shortbow", "Light Crossbow",
    "Arrows", "Bolts", "Leather Armor", "Studded Leather Armor", "Chain Shirt",
    "Scale Mail", "Breastplate", "Chain Mail", "Shield",
    # adventuring gear and tools
    "Rations", "Torch", "Oil", "Lantern, Hooded", "Rope, Hempen (50 feet)",
    "Grappling Hook", "Crowbar", "Healer's Kit", "Thieves' Tools", "Antitoxin",
    "Ink", "Holy Water (flask)", "Herbalism Kit", "Mason's Tools",
    "Cartographer's Tools", "Holy Symbol", "Arcane Focus", "Spellbook",
    "Explorer's Pack", "Burglar's Pack", "Priest's Pack", "Scholar's Pack",
    # magic items
    "Potion of Healing", "Potion of Greater Healing", "Potion of Water Breathing",
    "Ring of Swimming", "Cloak of Protection", "Boots of Elvenkind",
    "Wand of Magic Missiles", "Bag of Holding", "Weapon, +1", "Armor, +1",
    "Spell Scroll",
    # trade goods are not SRD-specific; one is allowed as a plain good
    "Wolf Pelt (trade good)",
}

# --------------------------------------------------------------------------
# Hygiene term lists.
# --------------------------------------------------------------------------

# Names and terms belonging to commercial settings, games, or non-SRD
# product identity. Matched case-insensitively as whole words or phrases
# in every content file. The mod must not use any of them.
THIRD_PARTY_IP_TERMS: List[str] = [
    "baldur", "faerun", "faerûn", "forgotten realms", "sword coast", "waterdeep",
    "neverwinter", "underdark", "menzoberranzan", "drizzt", "elminster",
    "mind flayer", "illithid", "illithids", "nautiloid", "beholder", "githyanki",
    "githzerai", "gith", "displacer beast", "yuan-ti", "umber hulk", "slaad",
    "kuo-toa", "carrion crawler", "thri-kreen", "greyhawk", "mordenkainen",
    "tasha", "xanathar", "volo", "eberron", "ravenloft", "strahd", "barovia",
    "dragonlance", "krynn", "planescape", "sigil", "spelljammer", "athas",
    "dark sun", "dragon age", "thedas", "ferelden", "pillars of eternity",
    "eora", "divinity", "rivellon", "pathfinder", "golarion", "elder scrolls",
    "tamriel", "skyrim", "witcher", "geralt", "middle-earth",
    "mordor", "hogwarts", "westeros", "owlbear", "bulette",
]

# Terms that must not appear anywhere in text about the mind demons, which
# are made of porcelain, brass, and bronze plate only.
MIND_DEMON_BANNED_TERMS: List[str] = [
    # organic appendages and soft anatomy
    "tentacle", "tentacles", "tendril", "tendrils", "feeler", "feelers",
    "antenna", "antennae", "proboscis", "maw", "fang", "fangs", "teeth",
    "tooth", "tongue", "tongues", "claw", "claws", "talon", "talons", "flesh",
    "fleshy", "slime", "slimy", "mucus", "squid", "octopus", "cephalopod",
    "eyestalk", "eyestalks", "eye-stalk", "eye-stalks", "brain", "brains",
    "skin", "hide", "sinew", "gut", "guts", "wing", "wings",
    # parasite and host themes
    "parasite", "parasites", "parasitic", "larva", "larvae", "tadpole",
    "tadpoles", "host", "hosts", "infest", "infests", "infestation", "infect",
    "infects", "infection", "implant", "implants", "spawn",
    # ships and vessels
    "ship", "ships", "nautiloid", "hull", "hulls", "sail", "sails", "deck",
    "decks", "helm", "vessel", "vessels", "mast", "masts", "keel",
]

# Retired display names from earlier drafts. They may survive only inside
# internal ids (lowercase tokens such as comp_bramwell or zone_gravel_bend,
# which are kept stable for save compatibility) and never in player-facing
# text or documentation prose. Matched case-insensitively as whole words.
RETIRED_DISPLAY_NAMES: List[str] = [
    "the toll of ironford", "ironford", "gravel bend", "copper kettle",
    "moss hollow", "quarry stockade", "flood-gate vault", "millers' watch",
    "millers watch", "the watch", "red oar crew", "red oar", "brass guild",
    "bramwell", "tamsin", "maren", "oswin", "hollow cantor", "cantor",
    "resonant whisper", "bell-crack pulse", "oath-toll", "wendeline",
]

# A string that is only an internal token: lowercase, digits, and id
# punctuation, no spaces. These are never shown to players.
ID_LIKE_RE = re.compile(r"^[a-z0-9_.:/+-]+$")
MD_CODE_RE = re.compile(r"```.*?```|`[^`\n]*`", re.DOTALL)
MD_URL_RE = re.compile(r"https?://\S+")

# Placeholder and unfinished-work markers. Scanned in every content file.
PLACEHOLDER_PATTERNS: List[str] = [
    r"\bTODO\b", r"\bTBD\b", r"\bFIXME\b", r"\bXXX\b", r"\bWIP\b",
    r"\bstub\b", r"\bstubs\b", r"\bstubbed\b", r"\bplaceholder\b",
    r"\bplaceholders\b", r"lorem ipsum", r"coming soon", r"\bto be written\b",
    r"\bfill (?:this|me) in\b", r"\binsert (?:text|name|here)\b",
]

BINARY_EXTENSIONS: Set[str] = {
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tga", ".webp", ".psd", ".svg",
    ".ogg", ".wav", ".mp3", ".flac", ".aiff", ".mid",
    ".glb", ".gltf", ".fbx", ".obj", ".blend", ".dae",
    ".ttf", ".otf", ".woff", ".woff2", ".zip", ".7z", ".tar", ".gz", ".pak",
}

TRIGGER_TYPES: Set[str] = {"talk", "chest", "door", "loot", "portal", "ambush", "encounter", "weir_protection"}
CONDITION_TYPES: Set[str] = {
    "flag_set", "flag_unset", "standing_at_least", "standing_at_most",
    "companion_in_party", "encounter_cleared", "quest_stage", "item_held",
    "skill_check", "interactable_used", "any", "all",
}
EFFECT_TYPES: Set[str] = {
    "set_flag", "clear_flag", "adjust_standing", "start_encounter",
    "start_dialogue", "grant_item", "grant_loot", "travel", "recruit_companion",
    "advance_quest", "unlock_module",
}
SPAWN_KINDS: Set[str] = {"party_entry", "encounter", "rest", "point_of_interest", "portal"}
COVER_KINDS: Set[str] = {"none", "half", "three_quarters", "full"}
HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")
ID_RE = re.compile(r"^[a-z0-9_.-]+$")
CONTENT_DOCS = ["README.md", "API.md", "ASSETS.md", "PLAN.md"]

# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------


class Mod:
    """Every JSON file of the mod, parsed, plus the raw text for hygiene scans."""

    def __init__(self, root: str):
        self.root = root
        self.files: Dict[str, Any] = {}
        self.raw: Dict[str, str] = {}
        self.parse_errors: List[str] = []
        for rel in self.json_paths():
            path = os.path.join(root, rel)
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    text = fh.read()
                self.raw[rel] = text
                self.files[rel] = json.loads(text)
            except FileNotFoundError:
                self.parse_errors.append(f"{rel}: file is missing")
            except json.JSONDecodeError as exc:
                self.parse_errors.append(f"{rel}: JSON parse error: {exc}")
        for rel in CONTENT_DOCS:
            path = os.path.join(root, rel)
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as fh:
                    self.raw[rel] = fh.read()

    def json_paths(self) -> List[str]:
        fixed = [
            "mod.json", "campaign.json", "modules.json", "encounters.json",
            "companion_stories.json", "factions.json", "asset_licenses.json",
        ]
        for sub in ("zones", "biomes"):
            folder = os.path.join(self.root, sub)
            if os.path.isdir(folder):
                for name in sorted(os.listdir(folder)):
                    if name.endswith(".json"):
                        fixed.append(f"{sub}/{name}")
        return fixed

    def get(self, rel: str) -> Any:
        return self.files.get(rel)

    def zones(self) -> Dict[str, Any]:
        return {k: v for k, v in self.files.items() if k.startswith("zones/")}

    def biomes(self) -> Dict[str, Any]:
        return {k: v for k, v in self.files.items() if k.startswith("biomes/")}


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------


def walk_strings(obj: Any, path: str = "") -> Iterable[Tuple[str, str]]:
    """Yield (json_path, string) for every string in a JSON value."""
    if isinstance(obj, str):
        yield path, obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_strings(v, f"{path}[{i}]")


def walk_dicts(obj: Any) -> Iterable[Dict[str, Any]]:
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from walk_dicts(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_dicts(v)


def require(obj: Dict[str, Any], key: str, typ: Any, where: str, errors: List[str], allow_none: bool = False) -> bool:
    if key not in obj:
        errors.append(f"{where}: missing required field '{key}'")
        return False
    val = obj[key]
    if val is None and allow_none:
        return True
    if not isinstance(val, typ):
        tname = typ.__name__ if hasattr(typ, "__name__") else str(typ)
        errors.append(f"{where}: field '{key}' must be {tname}, got {type(val).__name__}")
        return False
    return True


def word_regex(term: str) -> "re.Pattern[str]":
    return re.compile(r"(?<![\w-])" + re.escape(term) + r"(?![\w-])", re.IGNORECASE)


# --------------------------------------------------------------------------
# Index of ids across the whole mod
# --------------------------------------------------------------------------


class Index:
    def __init__(self, mod: Mod):
        self.mod = mod
        camp = mod.get("campaign.json") or {}
        self.flags: Set[str] = {f["id"] for f in camp.get("story_flags", []) if isinstance(f, dict) and "id" in f}
        self.items: Set[str] = {i["id"] for i in camp.get("key_items", []) if isinstance(i, dict) and "id" in i}
        self.endings: Set[str] = {e["id"] for e in camp.get("endings", []) if isinstance(e, dict) and "id" in e}
        self.acts: Set[str] = {a["id"] for a in camp.get("acts", []) if isinstance(a, dict) and "id" in a}
        fac = mod.get("factions.json") or {}
        self.factions: Set[str] = {f["id"] for f in fac.get("factions", []) if isinstance(f, dict) and "id" in f}
        mods = mod.get("modules.json") or {}
        self.modules: Dict[str, Any] = {m["id"]: m for m in mods.get("modules", []) if isinstance(m, dict) and "id" in m}
        enc = mod.get("encounters.json") or {}
        self.encounters: Dict[str, Any] = {e["id"]: e for e in enc.get("encounters", []) if isinstance(e, dict) and "id" in e}
        self.stat_blocks: Dict[str, Any] = enc.get("stat_blocks", {}) if isinstance(enc.get("stat_blocks"), dict) else {}
        self.loot_tables: Set[str] = {l["id"] for l in enc.get("loot_tables", []) if isinstance(l, dict) and "id" in l}
        comp = mod.get("companion_stories.json") or {}
        self.companions: Dict[str, Any] = {c["id"]: c for c in comp.get("companions", []) if isinstance(c, dict) and "id" in c}
        self.quests: Dict[str, Set[str]] = {}
        for c in self.companions.values():
            q = c.get("personal_quest") or {}
            if "id" in q:
                self.quests[q["id"]] = {s["id"] for s in q.get("stages", []) if isinstance(s, dict) and "id" in s}
        self.zones: Dict[str, Any] = {}
        self.zone_file: Dict[str, str] = {}
        for rel, z in mod.zones().items():
            if isinstance(z, dict) and "id" in z:
                self.zones[z["id"]] = z
                self.zone_file[z["id"]] = rel
        self.biomes: Dict[str, Any] = {}
        for rel, b in mod.biomes().items():
            if isinstance(b, dict) and "id" in b:
                self.biomes[b["id"]] = b
        self.npcs: Dict[str, str] = {}
        self.spawn_points: Dict[str, Set[str]] = {}
        self.structures: Dict[str, Set[str]] = {}
        for zid, z in self.zones.items():
            for n in z.get("npcs", []):
                if isinstance(n, dict) and "id" in n:
                    self.npcs[n["id"]] = zid
            self.spawn_points[zid] = {s["id"] for s in z.get("spawn_points", []) if isinstance(s, dict) and "id" in s}
            self.structures[zid] = {s["id"] for s in z.get("structures", []) if isinstance(s, dict) and "id" in s}
        assets = mod.get("asset_licenses.json") or {}
        self.asset_keys: Set[str] = set()
        for ref in assets.get("core_pack_references", []):
            if isinstance(ref, dict) and "key" in ref:
                self.asset_keys.add(ref["key"])
        for ref in assets.get("original_assets", []):
            if isinstance(ref, dict) and "id" in ref:
                self.asset_keys.add(ref["id"])
        self.candidate_assets: Dict[str, Any] = {}
        for ref in assets.get("optional_new_art_candidates", []):
            if isinstance(ref, dict) and "id" in ref:
                self.asset_keys.add(ref["id"])
                self.candidate_assets[ref["id"]] = ref
        self.interactables: Dict[str, Set[str]] = {}
        for eid, e in self.encounters.items():
            self.interactables[eid] = {i["id"] for i in e.get("interactables", []) if isinstance(i, dict) and "id" in i}
        self.all_interactables: Set[str] = set().union(*self.interactables.values()) if self.interactables else set()


# --------------------------------------------------------------------------
# Checks
# --------------------------------------------------------------------------


def check_parse(mod: Mod) -> List[str]:
    return list(mod.parse_errors)


def check_manifest(mod: Mod) -> List[str]:
    errors: List[str] = []
    m = mod.get("mod.json")
    if not isinstance(m, dict):
        return ["mod.json: must be a JSON object"]
    w = "mod.json"
    require(m, "schema_version", int, w, errors)
    require(m, "id", str, w, errors)
    require(m, "name", str, w, errors)
    require(m, "version", str, w, errors)
    require(m, "game_version", str, w, errors)
    require(m, "load_order", int, w, errors)
    require(m, "requires", list, w, errors)
    require(m, "conflicts", list, w, errors)
    require(m, "provides", list, w, errors)
    require(m, "enabled_by_default", bool, w, errors)
    if m.get("schema_version") != 1:
        errors.append("mod.json: schema_version must be 1")
    if m.get("enabled_by_default") is not False:
        errors.append("mod.json: enabled_by_default must be false")
    if not re.match(r"^\d+\.\d+\.\d+$", str(m.get("version", ""))):
        errors.append("mod.json: version must be MAJOR.MINOR.PATCH")
    camp = mod.get("campaign.json")
    if isinstance(camp, dict) and camp.get("mod_id") != m.get("id"):
        errors.append("campaign.json: mod_id must equal mod.json id")
    return errors


def check_file_headers(mod: Mod) -> List[str]:
    errors: List[str] = []
    expected = {
        "campaign.json": "campaign", "modules.json": "modules",
        "encounters.json": "encounters", "companion_stories.json": "companion_stories",
        "factions.json": "factions", "asset_licenses.json": "asset_licenses",
    }
    for rel, data in mod.files.items():
        if rel == "mod.json":
            continue
        if not isinstance(data, dict):
            errors.append(f"{rel}: top level must be a JSON object")
            continue
        if data.get("schema_version") != 1:
            errors.append(f"{rel}: schema_version must be 1")
        ft = data.get("file_type")
        want = expected.get(rel, "zone" if rel.startswith("zones/") else "biome" if rel.startswith("biomes/") else None)
        if ft != want:
            errors.append(f"{rel}: file_type must be '{want}', got {ft!r}")
        if rel.startswith(("zones/", "biomes/")):
            base = os.path.splitext(os.path.basename(rel))[0]
            if data.get("id") != base:
                errors.append(f"{rel}: id must equal the file name '{base}', got {data.get('id')!r}")
    return errors


def check_unique_ids(mod: Mod) -> List[str]:
    """Every id in the mod is unique within its namespace and across namespaces."""
    errors: List[str] = []
    seen: Dict[str, str] = {}

    def add(kind: str, value: Any, where: str, scope: str = "") -> None:
        if not isinstance(value, str):
            errors.append(f"{where}: id must be a string, got {type(value).__name__}")
            return
        if not ID_RE.match(value):
            errors.append(f"{where}: id '{value}' must be lowercase letters, digits, '_', '.', or '-'")
        key = f"{scope}:{value}" if scope else value
        if key in seen:
            errors.append(f"{where}: duplicate id '{value}' (first seen in {seen[key]})")
        else:
            seen[key] = where

    camp = mod.get("campaign.json") or {}
    for coll in ("story_flags", "key_items", "endings", "acts", "starting_hooks", "antagonists"):
        for i, entry in enumerate(camp.get(coll, [])):
            if isinstance(entry, dict):
                add(coll, entry.get("id"), f"campaign.json:{coll}[{i}]")
    for i, f in enumerate((mod.get("factions.json") or {}).get("factions", [])):
        add("faction", f.get("id"), f"factions.json:factions[{i}]")
        for j, t in enumerate(f.get("triggers", [])):
            add("faction_trigger", t.get("id"), f"factions.json:factions[{i}].triggers[{j}]")
    for i, m in enumerate((mod.get("modules.json") or {}).get("modules", [])):
        add("module", m.get("id"), f"modules.json:modules[{i}]")
        for j, r in enumerate(m.get("infiltration_routes", [])):
            add("route", r.get("id"), f"modules.json:modules[{i}].infiltration_routes[{j}]")
        for j, c in enumerate(m.get("notice_board_contracts", [])):
            add("contract", c.get("id"), f"modules.json:modules[{i}].notice_board_contracts[{j}]")
    enc = mod.get("encounters.json") or {}
    for i, e in enumerate(enc.get("encounters", [])):
        add("encounter", e.get("id"), f"encounters.json:encounters[{i}]")
        for j, it in enumerate(e.get("interactables", [])):
            add("interactable", it.get("id"), f"encounters.json:encounters[{i}].interactables[{j}]")
        for j, cw in enumerate(e.get("conditional_waves", [])):
            add("conditional_wave", cw.get("id"), f"encounters.json:encounters[{i}].conditional_waves[{j}]")
    for i, l in enumerate(enc.get("loot_tables", [])):
        add("loot_table", l.get("id"), f"encounters.json:loot_tables[{i}]")
    for sid in (enc.get("stat_blocks") or {}):
        if sid not in SRD_MONSTERS:
            add("stat_block", sid, f"encounters.json:stat_blocks.{sid}")
    for i, c in enumerate((mod.get("companion_stories.json") or {}).get("companions", [])):
        add("companion", c.get("id"), f"companion_stories.json:companions[{i}]")
        q = c.get("personal_quest") or {}
        if "id" in q:
            add("quest", q.get("id"), f"companion_stories.json:companions[{i}].personal_quest")
            for j, s in enumerate(q.get("stages", [])):
                add("stage", s.get("id"), f"companion_stories.json:companions[{i}].personal_quest.stages[{j}]", scope=str(q.get("id")))
            for j, r in enumerate(q.get("resolutions", [])):
                add("resolution", r.get("id"), f"companion_stories.json:companions[{i}].personal_quest.resolutions[{j}]")
        for j, b in enumerate(c.get("dialogue_beats", [])):
            add("beat", b.get("id"), f"companion_stories.json:companions[{i}].dialogue_beats[{j}]")
    for rel, z in mod.zones().items():
        add("zone", z.get("id"), rel)
        for i, s in enumerate(z.get("spawn_points", [])):
            add("spawn_point", s.get("id"), f"{rel}:spawn_points[{i}]", scope=str(z.get("id")))
        for i, n in enumerate(z.get("npcs", [])):
            add("npc", n.get("id"), f"{rel}:npcs[{i}]")
            for j, b in enumerate(n.get("dialogue_beats", [])):
                add("npc_beat", b.get("id"), f"{rel}:npcs[{i}].dialogue_beats[{j}]")
        for i, t in enumerate(z.get("triggers", [])):
            add("trigger", t.get("id"), f"{rel}:triggers[{i}]")
        for i, s in enumerate(z.get("structures", [])):
            add("structure", s.get("id"), f"{rel}:structures[{i}]")
    for rel, b in mod.biomes().items():
        add("biome", b.get("id"), rel)
    assets = mod.get("asset_licenses.json") or {}
    for i, r in enumerate(assets.get("core_pack_references", [])):
        add("asset", r.get("key"), f"asset_licenses.json:core_pack_references[{i}]")
    for i, r in enumerate(assets.get("optional_new_art_candidates", [])):
        add("asset", r.get("id"), f"asset_licenses.json:optional_new_art_candidates[{i}]")
    for i, r in enumerate(assets.get("original_assets", [])):
        add("asset", r.get("id"), f"asset_licenses.json:original_assets[{i}]")
    return errors


def _check_condition(cond: Any, idx: Index, where: str, errors: List[str]) -> None:
    if cond is None:
        return
    if not isinstance(cond, dict):
        errors.append(f"{where}: condition must be an object")
        return
    if "all" in cond or "any" in cond:
        for key in ("all", "any"):
            if key in cond:
                if not isinstance(cond[key], list):
                    errors.append(f"{where}: '{key}' must be a list")
                    continue
                for i, sub in enumerate(cond[key]):
                    _check_condition(sub, idx, f"{where}.{key}[{i}]", errors)
        if cond.get("type") not in (None, "all", "any"):
            errors.append(f"{where}: combined condition has stray type {cond.get('type')!r}")
        return
    ctype = cond.get("type")
    if ctype not in CONDITION_TYPES:
        errors.append(f"{where}: unknown condition type {ctype!r}")
        return
    if ctype in ("flag_set", "flag_unset"):
        if cond.get("flag") not in idx.flags:
            errors.append(f"{where}: unknown flag {cond.get('flag')!r}")
    elif ctype in ("standing_at_least", "standing_at_most"):
        if cond.get("faction_id") not in idx.factions:
            errors.append(f"{where}: unknown faction {cond.get('faction_id')!r}")
        if not isinstance(cond.get("value"), int) or not -100 <= cond["value"] <= 100:
            errors.append(f"{where}: standing value must be an integer in [-100, 100]")
    elif ctype == "companion_in_party":
        if cond.get("companion_id") not in idx.companions:
            errors.append(f"{where}: unknown companion {cond.get('companion_id')!r}")
    elif ctype == "encounter_cleared":
        if cond.get("encounter_id") not in idx.encounters:
            errors.append(f"{where}: unknown encounter {cond.get('encounter_id')!r}")
    elif ctype == "quest_stage":
        q = cond.get("quest_id")
        if q not in idx.quests:
            errors.append(f"{where}: unknown quest {q!r}")
        elif cond.get("stage_id") not in idx.quests[q]:
            errors.append(f"{where}: unknown stage {cond.get('stage_id')!r} for quest {q}")
    elif ctype == "item_held":
        if cond.get("item_id") not in idx.items:
            errors.append(f"{where}: unknown item {cond.get('item_id')!r}")
    elif ctype == "skill_check":
        if cond.get("ability") not in SRD_ABILITIES:
            errors.append(f"{where}: unknown ability {cond.get('ability')!r}")
        if cond.get("skill") not in SRD_SKILLS:
            errors.append(f"{where}: unknown skill {cond.get('skill')!r}")
        if not isinstance(cond.get("dc"), int) or not 5 <= cond["dc"] <= 30:
            errors.append(f"{where}: dc must be an integer in [5, 30]")
    elif ctype == "interactable_used":
        if cond.get("interactable_id") not in idx.all_interactables:
            errors.append(f"{where}: unknown interactable {cond.get('interactable_id')!r}")


def _check_effect(eff: Any, idx: Index, where: str, errors: List[str]) -> None:
    if not isinstance(eff, dict):
        errors.append(f"{where}: effect must be an object")
        return
    etype = eff.get("type")
    if etype not in EFFECT_TYPES:
        errors.append(f"{where}: unknown effect type {etype!r}")
        return
    if etype in ("set_flag", "clear_flag") and eff.get("flag") not in idx.flags:
        errors.append(f"{where}: unknown flag {eff.get('flag')!r}")
    elif etype == "adjust_standing":
        if eff.get("faction_id") not in idx.factions:
            errors.append(f"{where}: unknown faction {eff.get('faction_id')!r}")
        if not isinstance(eff.get("delta"), int):
            errors.append(f"{where}: delta must be an integer")
    elif etype == "start_encounter" and eff.get("encounter_id") not in idx.encounters:
        errors.append(f"{where}: unknown encounter {eff.get('encounter_id')!r}")
    elif etype == "start_dialogue" and eff.get("npc_id") not in idx.npcs:
        errors.append(f"{where}: unknown npc {eff.get('npc_id')!r}")
    elif etype == "grant_item" and eff.get("item_id") not in idx.items:
        errors.append(f"{where}: unknown item {eff.get('item_id')!r}")
    elif etype == "grant_loot" and eff.get("loot_table_id") not in idx.loot_tables:
        errors.append(f"{where}: unknown loot table {eff.get('loot_table_id')!r}")
    elif etype == "travel":
        z = eff.get("zone_id")
        if z not in idx.zones:
            errors.append(f"{where}: unknown zone {z!r}")
        elif eff.get("spawn_point") not in idx.spawn_points.get(z, set()):
            errors.append(f"{where}: unknown spawn point {eff.get('spawn_point')!r} in {z}")
    elif etype == "recruit_companion" and eff.get("companion_id") not in idx.companions:
        errors.append(f"{where}: unknown companion {eff.get('companion_id')!r}")
    elif etype == "advance_quest":
        q = eff.get("quest_id")
        if q not in idx.quests:
            errors.append(f"{where}: unknown quest {q!r}")
        elif eff.get("stage_id") not in idx.quests[q]:
            errors.append(f"{where}: unknown stage {eff.get('stage_id')!r} for quest {q}")
    elif etype == "unlock_module" and eff.get("module_id") not in idx.modules:
        errors.append(f"{where}: unknown module {eff.get('module_id')!r}")


def check_campaign(mod: Mod, idx: Index) -> List[str]:
    errors: List[str] = []
    camp = mod.get("campaign.json")
    if not isinstance(camp, dict):
        return ["campaign.json: must be a JSON object"]
    w = "campaign.json"
    for key, typ in (("id", str), ("title", str), ("party", dict), ("overview", dict), ("license", dict),
                     ("factions", list), ("companions", list), ("starting_hooks", list), ("acts", list),
                     ("endings", list), ("fallback_ending_id", str), ("level_milestones", list),
                     ("story_flags", list), ("key_items", list), ("antagonists", list)):
        require(camp, key, typ, w, errors)
    lic = camp.get("license", {})
    mech = lic.get("mechanics", {}) if isinstance(lic, dict) else {}
    if mech.get("short_name") != "SRD 5.2.1":
        errors.append(f"{w}: license.mechanics.short_name must be 'SRD 5.2.1'")
    if mech.get("license_short") != "CC-BY-4.0":
        errors.append(f"{w}: license.mechanics.license_short must be 'CC-BY-4.0'")
    if "Wizards of the Coast" not in str(mech.get("attribution_text", "")):
        errors.append(f"{w}: license.mechanics.attribution_text must carry the SRD attribution")
    cont = lic.get("content", {}) if isinstance(lic, dict) else {}
    if cont.get("license") != "MIT":
        errors.append(f"{w}: license.content.license must be 'MIT'")
    if set(camp.get("factions", [])) != idx.factions:
        errors.append(f"{w}: factions list must equal the ids in factions.json")
    if set(camp.get("companions", [])) != set(idx.companions):
        errors.append(f"{w}: companions list must equal the ids in companion_stories.json")
    party = camp.get("party", {})
    if party.get("level_start") != 1 or party.get("level_cap") != 5:
        errors.append(f"{w}: party must run from level 1 to level 5")
    for i, h in enumerate(camp.get("starting_hooks", [])):
        hw = f"{w}:starting_hooks[{i}]"
        z = h.get("start_zone_id")
        if z not in idx.zones:
            errors.append(f"{hw}: unknown zone {z!r}")
        elif h.get("start_spawn_point") not in idx.spawn_points.get(z, set()):
            errors.append(f"{hw}: unknown spawn point {h.get('start_spawn_point')!r}")
        for f in h.get("flags_set", []):
            if f not in idx.flags:
                errors.append(f"{hw}: unknown flag {f!r}")
        for b in h.get("suggested_backgrounds", []):
            if b not in SRD_BACKGROUNDS:
                errors.append(f"{hw}: background {b!r} is not an SRD 5.2.1 background")
    covered_modules: Set[str] = set()
    orders = []
    for i, a in enumerate(camp.get("acts", [])):
        aw = f"{w}:acts[{i}]"
        for key in ("id", "title", "order", "modules", "level_range", "goal", "key_beats", "exit_condition"):
            if key not in a:
                errors.append(f"{aw}: missing '{key}'")
        orders.append(a.get("order"))
        for m in a.get("modules", []):
            if m not in idx.modules:
                errors.append(f"{aw}: unknown module {m!r}")
            elif idx.modules[m].get("act_id") != a.get("id"):
                errors.append(f"{aw}: module {m} declares act_id {idx.modules[m].get('act_id')!r}")
            covered_modules.add(m)
        _check_condition(a.get("exit_condition"), idx, f"{aw}.exit_condition", errors)
    if sorted(orders) != list(range(1, len(orders) + 1)):
        errors.append(f"{w}: act orders must be 1..N without gaps")
    missing = set(idx.modules) - covered_modules
    if missing:
        errors.append(f"{w}: modules not placed in any act: {sorted(missing)}")
    if len(camp.get("endings", [])) != 3:
        errors.append(f"{w}: exactly three endings are required")
    priorities = []
    for i, e in enumerate(camp.get("endings", [])):
        ew = f"{w}:endings[{i}]"
        for key in ("id", "title", "priority", "summary", "conditions", "epilogue", "act_2_setup", "standing_adjustments"):
            if key not in e:
                errors.append(f"{ew}: missing '{key}'")
        priorities.append(e.get("priority"))
        _check_condition(e.get("conditions"), idx, f"{ew}.conditions", errors)
        for j, s in enumerate(e.get("standing_adjustments", [])):
            if s.get("faction_id") not in idx.factions:
                errors.append(f"{ew}.standing_adjustments[{j}]: unknown faction {s.get('faction_id')!r}")
        if not isinstance(e.get("epilogue"), list) or len(e.get("epilogue", [])) < 2:
            errors.append(f"{ew}: epilogue needs at least two lines")
    if sorted(priorities) != list(range(1, len(priorities) + 1)):
        errors.append(f"{w}: ending priorities must be 1..N without gaps")
    if camp.get("fallback_ending_id") not in idx.endings:
        errors.append(f"{w}: fallback_ending_id {camp.get('fallback_ending_id')!r} is not an ending")
    levels = []
    for i, lm in enumerate(camp.get("level_milestones", [])):
        levels.append(lm.get("level"))
        _check_condition(lm.get("condition"), idx, f"{w}:level_milestones[{i}].condition", errors)
    if levels != [2, 3, 4, 5]:
        errors.append(f"{w}: level_milestones must award levels 2, 3, 4, 5 in order")
    for i, f in enumerate(camp.get("story_flags", [])):
        if not isinstance(f.get("description"), str) or not f.get("description"):
            errors.append(f"{w}:story_flags[{i}]: description is required")
    for i, it in enumerate(camp.get("key_items", [])):
        iw = f"{w}:key_items[{i}]"
        for key in ("id", "name", "description"):
            if not isinstance(it.get(key), str) or not it.get(key):
                errors.append(f"{iw}: '{key}' is required")
        if "owner_companion_id" not in it:
            errors.append(f"{iw}: owner_companion_id is required (may be null)")
        elif it["owner_companion_id"] is not None and it["owner_companion_id"] not in idx.companions:
            errors.append(f"{iw}: unknown companion {it['owner_companion_id']!r}")
    for i, a in enumerate(camp.get("antagonists", [])):
        aw = f"{w}:antagonists[{i}]"
        for key in ("id", "name", "theme", "kind", "stat_block_id", "appearance", "lore", "abilities", "wants", "offers"):
            if key not in a:
                errors.append(f"{aw}: missing '{key}'")
        sb = idx.stat_blocks.get(a.get("stat_block_id"))
        if sb is None:
            errors.append(f"{aw}: unknown stat block {a.get('stat_block_id')!r}")
        else:
            names = {x.get("name") for x in sb.get("actions", [])} | {x.get("name") for x in sb.get("bonus_actions", [])}
            for ab in a.get("abilities", []):
                if ab not in names:
                    errors.append(f"{aw}: ability {ab!r} is not an action of {a.get('stat_block_id')}")
    cantor = next((a for a in camp.get("antagonists", []) if a.get("id") == "antag_hollow_cantor"), None)
    if cantor is None:
        errors.append(f"{w}: antagonist 'antag_hollow_cantor' is required")
    elif set(cantor.get("abilities", [])) != {"Called Name", "Shatter Note", "Broken Promise"}:
        errors.append(f"{w}: The Choirman must have exactly Called Name, Shatter Note, and Broken Promise")
    return errors


def check_factions(mod: Mod, idx: Index) -> List[str]:
    errors: List[str] = []
    fac = mod.get("factions.json")
    if not isinstance(fac, dict):
        return ["factions.json: must be a JSON object"]
    w = "factions.json"
    scale = fac.get("standing_scale", {})
    if scale.get("min") != -100 or scale.get("max") != 100:
        errors.append(f"{w}: standing_scale must run from -100 to 100")
    tiers = scale.get("tiers", [])
    if len(tiers) != 5:
        errors.append(f"{w}: five standing tiers are required")
    else:
        expected_min = -100
        for i, t in enumerate(tiers):
            if t.get("min") != expected_min:
                errors.append(f"{w}:standing_scale.tiers[{i}]: tiers must be contiguous (expected min {expected_min})")
            expected_min = (t.get("max") or 0) + 1
        if tiers[-1].get("max") != 100:
            errors.append(f"{w}: last tier must end at 100")
    factions = fac.get("factions", [])
    if len(factions) != 3:
        errors.append(f"{w}: exactly three factions are required")
    for i, f in enumerate(factions):
        fw = f"{w}:factions[{i}]"
        for key, typ in (("id", str), ("name", str), ("short_name", str), ("color", str), ("summary", str),
                         ("goals", list), ("home_zone_ids", list), ("leaders", list), ("starting_standing", int),
                         ("relations", dict), ("triggers", list), ("ending_effects", dict)):
            require(f, key, typ, fw, errors)
        if not HEX_RE.match(str(f.get("color", ""))):
            errors.append(f"{fw}: color must be a #rrggbb hex string")
        for z in f.get("home_zone_ids", []):
            if z not in idx.zones:
                errors.append(f"{fw}: unknown home zone {z!r}")
        for n in f.get("leaders", []):
            if n not in idx.npcs:
                errors.append(f"{fw}: unknown leader npc {n!r}")
        for other, val in f.get("relations", {}).items():
            if other not in idx.factions or other == f.get("id"):
                errors.append(f"{fw}: relation to unknown or self faction {other!r}")
            if not isinstance(val, int):
                errors.append(f"{fw}: relation value for {other} must be an integer")
        if set(f.get("relations", {}).keys()) != idx.factions - {f.get("id")}:
            errors.append(f"{fw}: relations must name every other faction exactly once")
        for j, t in enumerate(f.get("triggers", [])):
            tw = f"{fw}.triggers[{j}]"
            ev = t.get("event", {})
            if ev.get("type") == "flag_set":
                if ev.get("flag") not in idx.flags:
                    errors.append(f"{tw}: unknown flag {ev.get('flag')!r}")
            elif ev.get("type") == "encounter_cleared":
                if ev.get("encounter_id") not in idx.encounters:
                    errors.append(f"{tw}: unknown encounter {ev.get('encounter_id')!r}")
            else:
                errors.append(f"{tw}: event type must be flag_set or encounter_cleared")
            if not isinstance(t.get("delta"), int) or t["delta"] == 0:
                errors.append(f"{tw}: delta must be a non-zero integer")
            if not t.get("note"):
                errors.append(f"{tw}: note is required")
        effects = f.get("ending_effects", {})
        if set(effects.keys()) != idx.endings:
            errors.append(f"{fw}: ending_effects must cover every ending exactly once")
        for eid, eff in effects.items():
            if eff.get("outcome") not in {"best", "good", "bad", "worst"}:
                errors.append(f"{fw}.ending_effects.{eid}: outcome must be best, good, bad, or worst")
            if not eff.get("text"):
                errors.append(f"{fw}.ending_effects.{eid}: text is required")
    return errors


def check_modules(mod: Mod, idx: Index) -> List[str]:
    errors: List[str] = []
    mods = mod.get("modules.json")
    if not isinstance(mods, dict):
        return ["modules.json: must be a JSON object"]
    w = "modules.json"
    modules = mods.get("modules", [])
    if len(modules) != 5:
        errors.append(f"{w}: exactly five hub modules are required")
    all_encounters: List[str] = []
    for i, m in enumerate(modules):
        mw = f"{w}:modules[{i}]"
        for key, typ in (("id", str), ("name", str), ("order", int), ("milestone", str), ("act_id", str),
                         ("zone_id", str), ("biome_id", str), ("level_range", dict), ("summary", str),
                         ("teaches", list), ("encounters", list), ("companions_available", list),
                         ("unlock_condition", dict), ("completion_condition", dict), ("rest_sites", list),
                         ("exits", list)):
            require(m, key, typ, mw, errors)
        if m.get("act_id") not in idx.acts:
            errors.append(f"{mw}: unknown act {m.get('act_id')!r}")
        z = m.get("zone_id")
        if z not in idx.zones:
            errors.append(f"{mw}: unknown zone {z!r}")
        else:
            if idx.zones[z].get("module_id") != m.get("id"):
                errors.append(f"{mw}: zone {z} points back to module {idx.zones[z].get('module_id')!r}")
            if idx.zones[z].get("biome_id") != m.get("biome_id"):
                errors.append(f"{mw}: zone {z} biome {idx.zones[z].get('biome_id')!r} differs from module biome")
        if m.get("biome_id") not in idx.biomes:
            errors.append(f"{mw}: unknown biome {m.get('biome_id')!r}")
        lr = m.get("level_range", {})
        if not (isinstance(lr.get("min"), int) and isinstance(lr.get("max"), int) and 1 <= lr["min"] <= lr["max"] <= 5):
            errors.append(f"{mw}: level_range must satisfy 1 <= min <= max <= 5")
        if not m.get("encounters"):
            errors.append(f"{mw}: at least one encounter is required")
        for e in m.get("encounters", []):
            all_encounters.append(e)
            if e not in idx.encounters:
                errors.append(f"{mw}: unknown encounter {e!r}")
            else:
                enc = idx.encounters[e]
                if enc.get("module_id") != m.get("id"):
                    errors.append(f"{mw}: encounter {e} declares module_id {enc.get('module_id')!r}")
                pl = enc.get("party_level", {})
                if isinstance(lr.get("min"), int) and isinstance(pl.get("min"), int):
                    if pl["min"] < lr["min"] or pl.get("max", 99) > lr.get("max", 0):
                        errors.append(f"{mw}: encounter {e} party_level {pl} outside module level_range {lr}")
        for c in m.get("companions_available", []):
            if c not in idx.companions:
                errors.append(f"{mw}: unknown companion {c!r}")
            elif idx.companions[c].get("recruit_zone_id") != z:
                errors.append(f"{mw}: companion {c} recruits in {idx.companions[c].get('recruit_zone_id')!r}, not this module's zone")
        _check_condition(m.get("unlock_condition"), idx, f"{mw}.unlock_condition", errors)
        _check_condition(m.get("completion_condition"), idx, f"{mw}.completion_condition", errors)
        for j, r in enumerate(m.get("rest_sites", [])):
            if r.get("spawn_point") not in idx.spawn_points.get(z, set()):
                errors.append(f"{mw}.rest_sites[{j}]: unknown spawn point {r.get('spawn_point')!r}")
            if r.get("rest") not in {"short", "long"}:
                errors.append(f"{mw}.rest_sites[{j}]: rest must be short or long")
            _check_condition(r.get("condition"), idx, f"{mw}.rest_sites[{j}].condition", errors)
        zone_triggers = {t.get("id"): t for t in idx.zones.get(z, {}).get("triggers", [])}
        for j, ex in enumerate(m.get("exits", [])):
            xw = f"{mw}.exits[{j}]"
            if ex.get("to_module_id") not in idx.modules:
                errors.append(f"{xw}: unknown module {ex.get('to_module_id')!r}")
            t = zone_triggers.get(ex.get("via_portal_trigger"))
            if t is None:
                errors.append(f"{xw}: portal trigger {ex.get('via_portal_trigger')!r} not found in zone {z}")
            elif t.get("type") != "portal":
                errors.append(f"{xw}: trigger {ex.get('via_portal_trigger')} is not a portal")
            else:
                target_zone = t.get("payload", {}).get("target_zone_id")
                target_mod = idx.modules.get(ex.get("to_module_id"), {}).get("zone_id")
                if target_zone != target_mod:
                    errors.append(f"{xw}: portal leads to {target_zone!r}, module {ex.get('to_module_id')} lives in {target_mod!r}")
        for j, c in enumerate(m.get("notice_board_contracts", [])):
            cw = f"{mw}.notice_board_contracts[{j}]"
            if c.get("posted_by") not in idx.npcs:
                errors.append(f"{cw}: unknown npc {c.get('posted_by')!r}")
            if c.get("encounter_id") not in idx.encounters:
                errors.append(f"{cw}: unknown encounter {c.get('encounter_id')!r}")
            if c.get("completion_flag") is not None and c.get("completion_flag") not in idx.flags:
                errors.append(f"{cw}: unknown flag {c.get('completion_flag')!r}")
        routes = m.get("infiltration_routes", [])
        if m.get("id") == "mod_quarry_stockade":
            if len(routes) != 3 or {r.get("approach") for r in routes} != {"talk", "sneak", "fight"}:
                errors.append(f"{mw}: the Quarry Stockade needs exactly three routes: talk, sneak, fight")
        for j, r in enumerate(routes):
            rw = f"{mw}.infiltration_routes[{j}]"
            if r.get("entry_spawn_point") not in idx.spawn_points.get(z, set()):
                errors.append(f"{rw}: unknown spawn point {r.get('entry_spawn_point')!r}")
            for e in r.get("encounters", []):
                if e not in m.get("encounters", []):
                    errors.append(f"{rw}: encounter {e!r} is not one of the module's encounters")
            _check_condition(r.get("requirements"), idx, f"{rw}.requirements", errors)
            if r.get("flag_on_entry") not in idx.flags:
                errors.append(f"{rw}: unknown flag {r.get('flag_on_entry')!r}")
    if len(all_encounters) != len(set(all_encounters)):
        errors.append(f"{w}: an encounter is listed in more than one module")
    unplaced = set(idx.encounters) - set(all_encounters)
    if unplaced:
        errors.append(f"{w}: encounters not placed in any module: {sorted(unplaced)}")
    return errors


def _budget(enc_file: Dict[str, Any], level: int, band: str) -> int:
    table = enc_file.get("design_rules", {}).get("xp_budget_per_character", {})
    size = enc_file.get("design_rules", {}).get("party_size", 4)
    return int(table.get(str(level), {}).get(band, 0)) * size


def _difficulty(enc_file: Dict[str, Any], level: int, xp: int) -> str:
    if xp < _budget(enc_file, level, "moderate"):
        return "low"
    if xp < _budget(enc_file, level, "high"):
        return "moderate"
    return "high"


def _check_stat_block_mechanics(sid: str, sb: Dict[str, Any], errors: List[str]) -> None:
    w = f"encounters.json:stat_blocks.{sid}"
    kind = sb.get("kind")
    if kind == "srd":
        if sid not in SRD_MONSTERS:
            errors.append(f"{w}: '{sid}' is not an SRD 5.2.1 stat block name")
        if SRD_XP_BY_CR.get(str(sb.get("cr"))) != sb.get("xp"):
            errors.append(f"{w}: xp {sb.get('xp')} does not match CR {sb.get('cr')}")
        return
    if kind != "original":
        errors.append(f"{w}: kind must be 'srd' or 'original'")
        return
    for key in ("name", "theme", "srd_chassis", "creature_type", "size", "cr", "xp", "ability_scores",
                "senses", "languages", "immunities", "resistances", "vulnerabilities", "appearance", "traits", "actions"):
        if key not in sb:
            errors.append(f"{w}: original stat block missing '{key}'")
    if sb.get("srd_chassis") not in SRD_MONSTERS:
        errors.append(f"{w}: srd_chassis {sb.get('srd_chassis')!r} is not an SRD 5.2.1 stat block")
    if SRD_XP_BY_CR.get(str(sb.get("cr"))) != sb.get("xp"):
        errors.append(f"{w}: xp {sb.get('xp')} does not match CR {sb.get('cr')}")
    scores = sb.get("ability_scores", {})
    if set(scores.keys()) != {"str", "dex", "con", "int", "wis", "cha"}:
        errors.append(f"{w}: ability_scores must have exactly str, dex, con, int, wis, cha")
    for k, v in scores.items():
        if not isinstance(v, int) or not 1 <= v <= 30:
            errors.append(f"{w}: ability score {k} must be an integer 1..30")
    for d in sb.get("immunities", {}).get("damage", []):
        if d not in SRD_DAMAGE_TYPES:
            errors.append(f"{w}: damage immunity {d!r} is not an SRD damage type")
    for c in sb.get("immunities", {}).get("conditions", []):
        if c not in SRD_CONDITIONS:
            errors.append(f"{w}: condition immunity {c!r} is not an SRD condition")
    for d in sb.get("resistances", []) + sb.get("vulnerabilities", []):
        if d not in SRD_DAMAGE_TYPES:
            errors.append(f"{w}: resistance/vulnerability {d!r} is not an SRD damage type")
    for coll in ("actions", "bonus_actions"):
        for i, a in enumerate(sb.get(coll, [])):
            aw = f"{w}.{coll}[{i}]"
            if not a.get("name") or not a.get("text"):
                errors.append(f"{aw}: name and text are required")
            kind = a.get("kind")
            if kind not in {"attack", "save", "utility"}:
                errors.append(f"{aw}: kind must be attack, save, or utility")
            if kind == "attack":
                if not isinstance(a.get("attack_bonus"), int):
                    errors.append(f"{aw}: attack needs integer attack_bonus")
                if "reach_ft" not in a and "range_ft" not in a:
                    errors.append(f"{aw}: attack needs reach_ft or range_ft")
            if kind == "save":
                s = a.get("save", {})
                if s.get("ability") not in SRD_ABILITIES:
                    errors.append(f"{aw}: save ability {s.get('ability')!r} is not an SRD ability")
                if not isinstance(s.get("dc"), int) or not 5 <= s["dc"] <= 30:
                    errors.append(f"{aw}: save dc must be an integer 5..30")
            for j, d in enumerate(a.get("damage", [])):
                if d.get("type") not in SRD_DAMAGE_TYPES:
                    errors.append(f"{aw}.damage[{j}]: {d.get('type')!r} is not an SRD damage type")
                if not re.match(r"^\d+d\d+(\+\d+)?$", str(d.get("dice", ""))):
                    errors.append(f"{aw}.damage[{j}]: dice {d.get('dice')!r} must look like 2d6 or 2d6+3")
            for c in a.get("conditions", []):
                if c not in SRD_CONDITIONS:
                    errors.append(f"{aw}: condition {c!r} is not an SRD condition")
            if "recharge" in a and not re.match(r"^[1-6](-6)?$", str(a["recharge"])):
                errors.append(f"{aw}: recharge must look like '5-6' or '6'")


def check_encounters(mod: Mod, idx: Index) -> List[str]:
    errors: List[str] = []
    enc_file = mod.get("encounters.json")
    if not isinstance(enc_file, dict):
        return ["encounters.json: must be a JSON object"]
    w = "encounters.json"
    rules = enc_file.get("design_rules", {})
    if rules.get("ruleset") != "SRD 5.2.1":
        errors.append(f"{w}: design_rules.ruleset must be 'SRD 5.2.1'")
    table = rules.get("xp_budget_per_character", {})
    if set(table.keys()) != {"1", "2", "3", "4", "5"}:
        errors.append(f"{w}: xp_budget_per_character must cover levels 1..5")
    for lvl, row in table.items():
        if not (row.get("low", 0) < row.get("moderate", 0) < row.get("high", 0)):
            errors.append(f"{w}: xp budget for level {lvl} must increase low < moderate < high")
    for sid, sb in idx.stat_blocks.items():
        _check_stat_block_mechanics(sid, sb, errors)
    used_blocks: Set[str] = set()
    used_loot: Set[str] = set()
    encounters = enc_file.get("encounters", [])
    if not 14 <= len(encounters) <= 18:
        errors.append(f"{w}: expected about sixteen encounters, found {len(encounters)}")
    for i, l in enumerate(enc_file.get("loot_tables", [])):
        lw = f"{w}:loot_tables[{i}]"
        if not re.match(r"^(\d+d\d+|0)$", str(l.get("gold", {}).get("dice", ""))):
            errors.append(f"{lw}: gold.dice must look like 3d6 or 0")
        for j, e in enumerate(l.get("entries", [])):
            if e.get("srd_item") not in SRD_ITEMS:
                errors.append(f"{lw}.entries[{j}]: item {e.get('srd_item')!r} is not on the SRD item allow-list")
            if not isinstance(e.get("qty"), int) or e["qty"] < 1:
                errors.append(f"{lw}.entries[{j}]: qty must be a positive integer")
            if not isinstance(e.get("chance"), (int, float)) or not 0 < e["chance"] <= 1:
                errors.append(f"{lw}.entries[{j}]: chance must be in (0, 1]")
    for i, e in enumerate(encounters):
        ew = f"{w}:encounters[{i}]({e.get('id')})"
        for key, typ in (("id", str), ("name", str), ("module_id", str), ("zone_id", str), ("spawn_point", str),
                         ("party_level", dict), ("flags", dict), ("terrain_tags", list), ("cover", list),
                         ("elevation", list), ("map", dict), ("setup", str), ("enemies", list), ("allies", list),
                         ("waves", list), ("hazards", list), ("xp_total", int), ("difficulty", str),
                         ("rewards", dict), ("notes", str)):
            require(e, key, typ, ew, errors)
        if "negotiation" not in e or "stealth" not in e:
            errors.append(f"{ew}: negotiation and stealth keys are required (may be null)")
        flags = e.get("flags", {})
        if set(flags.keys()) != {"negotiable", "stealth", "combat", "ambush", "boss"}:
            errors.append(f"{ew}: flags must be exactly negotiable, stealth, combat, ambush, boss")
        if flags.get("negotiable") and not e.get("negotiation"):
            errors.append(f"{ew}: negotiable encounter needs a negotiation block")
        if e.get("negotiation") and not flags.get("negotiable"):
            errors.append(f"{ew}: negotiation block present but negotiable flag is false")
        if flags.get("stealth") and not e.get("stealth"):
            errors.append(f"{ew}: stealth encounter needs a stealth block")
        if e.get("stealth") and not flags.get("stealth"):
            errors.append(f"{ew}: stealth block present but stealth flag is false")
        if flags.get("ambush") and not e.get("ambush"):
            errors.append(f"{ew}: ambush encounter needs an ambush block")
        if flags.get("boss") and not e.get("boss"):
            errors.append(f"{ew}: boss encounter needs a boss block with phases")
        if not e.get("terrain_tags"):
            errors.append(f"{ew}: terrain_tags must not be empty")
        for c in e.get("cover", []):
            if not re.match(r"^(half|three_quarters|full):[a-z0-9_]+$", str(c)):
                errors.append(f"{ew}: cover tag {c!r} must look like half:driftwood_pile")
        for el in e.get("elevation", []):
            if not re.match(r"^(low|mid|high):[a-z0-9_]+$", str(el)):
                errors.append(f"{ew}: elevation tag {el!r} must look like high:ridge")
        if e.get("module_id") not in idx.modules:
            errors.append(f"{ew}: unknown module {e.get('module_id')!r}")
        z = e.get("zone_id")
        if z not in idx.zones:
            errors.append(f"{ew}: unknown zone {z!r}")
        else:
            if idx.modules.get(e.get("module_id"), {}).get("zone_id") != z:
                errors.append(f"{ew}: zone {z} is not the zone of module {e.get('module_id')}")
            if e.get("spawn_point") not in idx.spawn_points.get(z, set()):
                errors.append(f"{ew}: unknown spawn point {e.get('spawn_point')!r} in {z}")
        pl = e.get("party_level", {})
        if not (isinstance(pl.get("min"), int) and isinstance(pl.get("max"), int) and 1 <= pl["min"] <= pl["max"] <= 5):
            errors.append(f"{ew}: party_level must satisfy 1 <= min <= max <= 5")
        mp = e.get("map", {})
        if mp.get("biome_id") not in idx.biomes:
            errors.append(f"{ew}: map biome {mp.get('biome_id')!r} unknown")
        elif z in idx.zones and idx.zones[z].get("biome_id") != mp.get("biome_id"):
            errors.append(f"{ew}: map biome differs from zone biome")
        if not (isinstance(mp.get("width"), int) and isinstance(mp.get("height"), int) and 8 <= mp["width"] <= 64 and 8 <= mp["height"] <= 64):
            errors.append(f"{ew}: map width/height must be integers 8..64")
        if not isinstance(mp.get("seed_offset"), int):
            errors.append(f"{ew}: map.seed_offset must be an integer")
        xp = 0

        def count_enemies(enemies: List[Dict[str, Any]], where: str) -> int:
            total = 0
            for j, en in enumerate(enemies):
                sb = en.get("stat_block")
                if sb not in idx.stat_blocks:
                    errors.append(f"{where}[{j}]: unknown stat block {sb!r}")
                    continue
                used_blocks.add(sb)
                if not isinstance(en.get("count"), int) or en["count"] < 1:
                    errors.append(f"{where}[{j}]: count must be a positive integer")
                    continue
                if not en.get("role") or not en.get("placement"):
                    errors.append(f"{where}[{j}]: role and placement are required")
                if en.get("npc_id") is not None and en.get("npc_id") not in idx.npcs:
                    errors.append(f"{where}[{j}]: unknown npc {en.get('npc_id')!r}")
                if "absent_if" in en:
                    _check_condition(en["absent_if"], idx, f"{where}[{j}].absent_if", errors)
                if en.get("non_combatant"):
                    continue
                total += en["count"] * int(idx.stat_blocks[sb].get("xp", 0))
            return total

        if not e.get("enemies"):
            errors.append(f"{ew}: enemies must not be empty")
        xp += count_enemies(e.get("enemies", []), f"{ew}.enemies")
        for j, wv in enumerate(e.get("waves", [])):
            ww = f"{ew}.waves[{j}]"
            trig = wv.get("trigger", {})
            if trig.get("type") not in {"round", "enemies_below", "water_level"}:
                errors.append(f"{ww}: wave trigger type must be round, enemies_below, or water_level")
            xp += count_enemies(wv.get("enemies", []), f"{ww}.enemies")
        for j, cw in enumerate(e.get("conditional_waves", [])):
            cww = f"{ew}.conditional_waves[{j}]"
            _check_condition(cw.get("condition"), idx, f"{cww}.condition", errors)
            cxp = count_enemies(cw.get("enemies", []), f"{cww}.enemies")
            if cw.get("xp") != cxp:
                errors.append(f"{cww}: xp {cw.get('xp')} does not match enemy sum {cxp}")
            for f in cw.get("on_defeat_flags_set", []):
                if f not in idx.flags:
                    errors.append(f"{cww}: unknown flag {f!r}")
        if e.get("xp_total") != xp:
            errors.append(f"{ew}: xp_total {e.get('xp_total')} does not match enemy sum {xp}")
        if isinstance(pl.get("min"), int):
            lo = _budget(enc_file, pl["min"], "low")
            hi = _budget(enc_file, pl.get("max", pl["min"]), "high")
            if not lo <= xp <= hi:
                errors.append(f"{ew}: xp_total {xp} outside budget band [{lo}, {hi}] for levels {pl}")
            want = _difficulty(enc_file, pl["min"], xp)
            if e.get("difficulty") != want:
                errors.append(f"{ew}: difficulty should be '{want}' for {xp} XP at level {pl['min']}, got {e.get('difficulty')!r}")
        for j, al in enumerate(e.get("allies", [])):
            aw = f"{ew}.allies[{j}]"
            if "companion_id" in al:
                if al["companion_id"] not in idx.companions:
                    errors.append(f"{aw}: unknown companion {al['companion_id']!r}")
            elif "npc_id" in al:
                if al["npc_id"] not in idx.npcs:
                    errors.append(f"{aw}: unknown npc {al['npc_id']!r}")
                if al.get("stat_block") not in idx.stat_blocks:
                    errors.append(f"{aw}: unknown stat block {al.get('stat_block')!r}")
            else:
                errors.append(f"{aw}: ally needs companion_id or npc_id")
            if "joins_if" not in al:
                errors.append(f"{aw}: joins_if is required (may be null)")
            else:
                _check_condition(al["joins_if"], idx, f"{aw}.joins_if", errors)
        neg = e.get("negotiation")
        if neg:
            nw = f"{ew}.negotiation"
            if neg.get("npc_id") not in idx.npcs:
                errors.append(f"{nw}: unknown npc {neg.get('npc_id')!r}")
            if not neg.get("opening"):
                errors.append(f"{nw}: opening text is required")
            if not neg.get("checks"):
                errors.append(f"{nw}: at least one check is required")
            for j, ch in enumerate(neg.get("checks", [])):
                if ch.get("skill") not in SRD_SKILLS or ch.get("ability") not in SRD_ABILITIES:
                    errors.append(f"{nw}.checks[{j}]: skill/ability must be SRD names")
                if not isinstance(ch.get("dc"), int) or not 5 <= ch["dc"] <= 30:
                    errors.append(f"{nw}.checks[{j}]: dc must be an integer 5..30")
                for k, mo in enumerate(ch.get("modifiers", [])):
                    _check_condition(mo.get("condition"), idx, f"{nw}.checks[{j}].modifiers[{k}].condition", errors)
                    if not isinstance(mo.get("dc_delta"), int):
                        errors.append(f"{nw}.checks[{j}].modifiers[{k}]: dc_delta must be an integer")
            for branch in ("success", "failure"):
                if not isinstance(neg.get(branch), dict) or not neg[branch].get("text"):
                    errors.append(f"{nw}: {branch} branch with text is required")
            for f in (neg.get("success") or {}).get("flags_set", []):
                if f not in idx.flags:
                    errors.append(f"{nw}.success: unknown flag {f!r}")
            for s in (neg.get("success") or {}).get("standing", []):
                if s.get("faction_id") not in idx.factions:
                    errors.append(f"{nw}.success: unknown faction {s.get('faction_id')!r}")
            if (neg.get("failure") or {}).get("starts_combat") is not True:
                errors.append(f"{nw}.failure: starts_combat must be true")
        st = e.get("stealth")
        if st:
            sw = f"{ew}.stealth"
            gc = st.get("group_check", {})
            if gc.get("skill") not in SRD_SKILLS or gc.get("ability") not in SRD_ABILITIES:
                errors.append(f"{sw}: group_check skill/ability must be SRD names")
            if not isinstance(gc.get("dc"), int):
                errors.append(f"{sw}: group_check dc must be an integer")
            for f in (st.get("success") or {}).get("flags_set", []):
                if f not in idx.flags:
                    errors.append(f"{sw}.success: unknown flag {f!r}")
            if (st.get("failure") or {}).get("starts_combat") is not True:
                errors.append(f"{sw}.failure: starts_combat must be true")
        if e.get("ambush") and not isinstance(e["ambush"].get("perception_dc"), int):
            errors.append(f"{ew}.ambush: perception_dc must be an integer")
        if e.get("boss"):
            phases = e["boss"].get("phases", [])
            if len(phases) < 2:
                errors.append(f"{ew}.boss: at least two phases are required")
            fr = [p.get("at_hp_fraction") for p in phases]
            if fr != sorted(fr, reverse=True) or any(not isinstance(x, (int, float)) or not 0 < x <= 1 for x in fr):
                errors.append(f"{ew}.boss: phases must have descending at_hp_fraction in (0, 1]")
        for j, hz in enumerate(e.get("hazards", [])):
            hw = f"{ew}.hazards[{j}]"
            if not hz.get("type"):
                errors.append(f"{hw}: type is required")
            if hz.get("type") == "rising_water":
                for key in ("start_level", "rise_every_rounds", "levels", "stop_condition"):
                    if key not in hz:
                        errors.append(f"{hw}: rising_water needs '{key}'")
                levels = [lv.get("level") for lv in hz.get("levels", [])]
                if levels != list(range(len(levels))):
                    errors.append(f"{hw}: rising_water levels must be 0..N in order")
                for key in ("weir_damaged_flag", "slow_if_flag", "skip_if_flag", "stop_flag"):
                    if hz.get(key) is not None and hz.get(key) not in idx.flags and key in hz:
                        errors.append(f"{hw}: unknown flag {hz.get(key)!r} in {key}")
                _check_condition(hz.get("stop_condition"), idx, f"{hw}.stop_condition", errors)
            elif not hz.get("text"):
                errors.append(f"{hw}: text is required")
        for j, it in enumerate(e.get("interactables", [])):
            iw = f"{ew}.interactables[{j}]"
            if it.get("action") != "Utilize":
                errors.append(f"{iw}: action must be the SRD 'Utilize' action")
            if not isinstance(it.get("turns_required"), int) or it["turns_required"] < 1:
                errors.append(f"{iw}: turns_required must be a positive integer")
            if it.get("requires_item_id") is not None and "requires_item_id" in it and it["requires_item_id"] not in idx.items:
                errors.append(f"{iw}: unknown item {it.get('requires_item_id')!r}")
            if it.get("requires_flag") is not None and "requires_flag" in it and it["requires_flag"] not in idx.flags:
                errors.append(f"{iw}: unknown flag {it.get('requires_flag')!r}")
            for f in it.get("flags_set", []):
                if f not in idx.flags:
                    errors.append(f"{iw}: unknown flag {f!r}")
        wp = e.get("weir_protection")
        if wp:
            ww = f"{ew}.weir_protection"
            if wp.get("structure_id") not in idx.structures.get(z, set()):
                errors.append(f"{ww}: structure {wp.get('structure_id')!r} not declared in zone {z}")
            for key in ("breach_flag", "protected_flag"):
                if key not in wp:
                    errors.append(f"{ww}: '{key}' is required (may be null)")
                elif wp[key] is not None and wp[key] not in idx.flags:
                    errors.append(f"{ww}: unknown flag {wp[key]!r}")
        rw = e.get("rewards", {})
        for key in ("gold", "loot_table_id", "items", "flags_set", "standing"):
            if key not in rw:
                errors.append(f"{ew}.rewards: missing '{key}'")
        if rw.get("loot_table_id") not in idx.loot_tables:
            errors.append(f"{ew}.rewards: unknown loot table {rw.get('loot_table_id')!r}")
        else:
            used_loot.add(rw["loot_table_id"])
        for it in rw.get("items", []):
            if it not in idx.items:
                errors.append(f"{ew}.rewards: unknown item {it!r}")
        for f in rw.get("flags_set", []):
            if f not in idx.flags:
                errors.append(f"{ew}.rewards: unknown flag {f!r}")
        for s in rw.get("standing", []):
            if s.get("faction_id") not in idx.factions or not isinstance(s.get("delta"), int):
                errors.append(f"{ew}.rewards.standing: needs a known faction_id and integer delta")
    unused = set(idx.stat_blocks) - used_blocks
    for rel, z in mod.zones().items():
        for n in z.get("npcs", []):
            if n.get("stat_block") in unused:
                unused.discard(n["stat_block"])
        for al in (e.get("allies", []) for e in encounters):
            for a in al:
                unused.discard(a.get("stat_block"))
    if unused:
        errors.append(f"{w}: stat blocks declared but never used: {sorted(unused)}")
    # Mind demon stat blocks must carry the three named abilities between them.
    original = {sid: sb for sid, sb in idx.stat_blocks.items() if sb.get("kind") == "original"}
    names = set()
    for sb in original.values():
        names |= {a.get("name") for a in sb.get("actions", [])}
    for ability in ("Called Name", "Shatter Note", "Broken Promise"):
        if ability not in names:
            errors.append(f"{w}: no original stat block has the ability '{ability}'")
    for sid, sb in original.items():
        if sb.get("theme") != "mind_demon":
            errors.append(f"{w}: original stat block {sid} must declare theme 'mind_demon'")
    finale = idx.encounters.get("enc_fv_hollow_cantor_finale")
    if finale is None:
        errors.append(f"{w}: the finale encounter 'enc_fv_hollow_cantor_finale' is required")
    else:
        if not any(en.get("stat_block") == "the_hollow_cantor" for en in finale.get("enemies", [])):
            errors.append(f"{w}: the finale must field the_hollow_cantor (The Choirman)")
        if not any(h.get("type") == "rising_water" for h in finale.get("hazards", [])):
            errors.append(f"{w}: the finale must have a rising_water hazard")
    return errors


def check_companions(mod: Mod, idx: Index) -> List[str]:
    errors: List[str] = []
    comp = mod.get("companion_stories.json")
    if not isinstance(comp, dict):
        return ["companion_stories.json: must be a JSON object"]
    w = "companion_stories.json"
    companions = comp.get("companions", [])
    if len(companions) != 4:
        errors.append(f"{w}: exactly four companions are required")
    expected = {("Willem", "Human", "Fighter"), ("Peg", "Halfling", "Rogue"), ("Berta", "Dwarf", "Cleric"), ("Cedric", "Elf", "Wizard")}
    found = {(c.get("name"), c.get("species"), c.get("class")) for c in companions}
    if found != expected:
        errors.append(f"{w}: companions must be Willem (Human Fighter), Peg (Halfling Rogue), Berta (Dwarf Cleric), Cedric (Elf Wizard)")
    speakers = set(idx.npcs) | set(idx.companions) | {"player"}
    for i, c in enumerate(companions):
        cw = f"{w}:companions[{i}]({c.get('id')})"
        for key, typ in (("id", str), ("name", str), ("full_name", str), ("species", str), ("class", str),
                         ("subclass", str), ("subclass_level", int), ("background", str), ("starting_level", int),
                         ("npc_id", str), ("recruit_zone_id", str), ("recruit_spawn_point", str), ("recruit_flag", str),
                         ("portrait_asset_id", str), ("build", dict), ("voice", str), ("wants", str), ("fears", str),
                         ("recruitment_hook", dict), ("personal_quest", dict), ("dialogue_beats", list),
                         ("faction_reactions", dict), ("approval", dict), ("banter", list)):
            require(c, key, typ, cw, errors)
        if c.get("species") not in SRD_SPECIES:
            errors.append(f"{cw}: species {c.get('species')!r} is not SRD 5.2.1")
        cls = c.get("class")
        if cls not in SRD_CLASSES:
            errors.append(f"{cw}: class {cls!r} is not SRD 5.2.1")
        elif c.get("subclass") not in SRD_CLASSES[cls]:
            errors.append(f"{cw}: subclass {c.get('subclass')!r} is not the SRD 5.2.1 subclass for {cls}")
        if c.get("background") not in SRD_BACKGROUNDS:
            errors.append(f"{cw}: background {c.get('background')!r} is not SRD 5.2.1")
        if c.get("subclass_level") != 3:
            errors.append(f"{cw}: subclass_level must be 3 under SRD 5.2.1")
        if c.get("npc_id") not in idx.npcs:
            errors.append(f"{cw}: unknown npc {c.get('npc_id')!r}")
        else:
            zone_of_npc = idx.npcs[c["npc_id"]]
            if zone_of_npc != c.get("recruit_zone_id"):
                errors.append(f"{cw}: npc {c['npc_id']} lives in {zone_of_npc}, recruit_zone_id says {c.get('recruit_zone_id')!r}")
            npc = next(n for n in idx.zones[zone_of_npc]["npcs"] if n["id"] == c["npc_id"])
            if npc.get("companion_id") != c.get("id"):
                errors.append(f"{cw}: npc {c['npc_id']} does not point back with companion_id")
        rz = c.get("recruit_zone_id")
        if rz not in idx.zones:
            errors.append(f"{cw}: unknown recruit zone {rz!r}")
        elif c.get("recruit_spawn_point") not in idx.spawn_points.get(rz, set()):
            errors.append(f"{cw}: unknown recruit spawn point {c.get('recruit_spawn_point')!r}")
        if c.get("recruit_flag") not in idx.flags:
            errors.append(f"{cw}: unknown recruit flag {c.get('recruit_flag')!r}")
        if c.get("portrait_asset_id") not in idx.asset_keys:
            errors.append(f"{cw}: portrait asset {c.get('portrait_asset_id')!r} not in asset_licenses.json")
        build = c.get("build", {})
        scores = build.get("ability_scores", {})
        if set(scores.keys()) != {"str", "dex", "con", "int", "wis", "cha"}:
            errors.append(f"{cw}.build: ability_scores must have exactly str, dex, con, int, wis, cha")
        for sk in build.get("skills", []) + build.get("expertise", []):
            if sk not in SRD_SKILLS:
                errors.append(f"{cw}.build: skill {sk!r} is not SRD 5.2.1")
        for sp in build.get("spells", []):
            if sp not in SRD_SPELLS:
                errors.append(f"{cw}.build: spell {sp!r} is not on the SRD spell allow-list")
        for it in build.get("equipment", []):
            if it not in SRD_ITEMS:
                errors.append(f"{cw}.build: equipment {it!r} is not on the SRD item allow-list")
        if cls in ("Cleric", "Wizard") and not build.get("spells"):
            errors.append(f"{cw}.build: a {cls} needs spells")
        hook = c.get("recruitment_hook", {})
        for key in ("text", "conditions", "refusal_text"):
            if key not in hook:
                errors.append(f"{cw}.recruitment_hook: missing '{key}'")
        for j, cond in enumerate(hook.get("conditions", [])):
            _check_condition(cond, idx, f"{cw}.recruitment_hook.conditions[{j}]", errors)
        q = c.get("personal_quest", {})
        for key in ("id", "title", "summary", "stages", "resolutions"):
            if key not in q:
                errors.append(f"{cw}.personal_quest: missing '{key}'")
        beat_ids = {b.get("id") for b in c.get("dialogue_beats", [])}
        if len(q.get("stages", [])) < 3:
            errors.append(f"{cw}.personal_quest: at least three stages are required")
        for j, s in enumerate(q.get("stages", [])):
            sw = f"{cw}.personal_quest.stages[{j}]"
            for key in ("id", "title", "zone_id", "objective", "completion", "beat_ids"):
                if key not in s:
                    errors.append(f"{sw}: missing '{key}'")
            if s.get("zone_id") not in idx.zones:
                errors.append(f"{sw}: unknown zone {s.get('zone_id')!r}")
            _check_condition(s.get("completion"), idx, f"{sw}.completion", errors)
            for b in s.get("beat_ids", []):
                if b not in beat_ids:
                    errors.append(f"{sw}: beat {b!r} is not one of this companion's dialogue beats")
        if not q.get("resolutions"):
            errors.append(f"{cw}.personal_quest: at least one resolution is required")
        for j, r in enumerate(q.get("resolutions", [])):
            rw = f"{cw}.personal_quest.resolutions[{j}]"
            _check_condition(r.get("condition"), idx, f"{rw}.condition", errors)
            if not r.get("text") or not isinstance(r.get("approval_delta"), int):
                errors.append(f"{rw}: text and integer approval_delta are required")
        if len(c.get("dialogue_beats", [])) < 4:
            errors.append(f"{cw}: at least four dialogue beats are required")
        for j, b in enumerate(c.get("dialogue_beats", [])):
            bw = f"{cw}.dialogue_beats[{j}]"
            where = b.get("where", {})
            z = where.get("zone_id")
            if z not in idx.zones:
                errors.append(f"{bw}: unknown zone {z!r}")
            elif where.get("spawn_point") not in idx.spawn_points.get(z, set()):
                errors.append(f"{bw}: unknown spawn point {where.get('spawn_point')!r}")
            _check_condition(b.get("trigger"), idx, f"{bw}.trigger", errors)
            if not b.get("lines"):
                errors.append(f"{bw}: lines must not be empty")
            choice_ids = {ln.get("choice_id") for ln in b.get("lines", []) if ln.get("choice_id")}
            for k, ln in enumerate(b.get("lines", [])):
                lw = f"{bw}.lines[{k}]"
                if ln.get("speaker") not in speakers:
                    errors.append(f"{lw}: unknown speaker {ln.get('speaker')!r}")
                if not ln.get("text"):
                    errors.append(f"{lw}: text is required")
                if ln.get("speaker") != "player" and ln.get("choice_id"):
                    errors.append(f"{lw}: only player lines may carry choice_id")
                if ln.get("requires_choice_id") and ln["requires_choice_id"] not in choice_ids:
                    errors.append(f"{lw}: requires_choice_id {ln['requires_choice_id']!r} not offered in this beat")
                for m_, eff in enumerate(ln.get("effects", [])):
                    _check_effect(eff, idx, f"{lw}.effects[{m_}]", errors)
        fr = c.get("faction_reactions", {})
        if set(fr.keys()) != idx.factions:
            errors.append(f"{cw}: faction_reactions must cover every faction exactly once")
        for fid, react in fr.items():
            if not react.get("stance") or not react.get("line"):
                errors.append(f"{cw}.faction_reactions.{fid}: stance and line are required")
            for j, ev in enumerate(react.get("approval_events", [])):
                evw = f"{cw}.faction_reactions.{fid}.approval_events[{j}]"
                e = ev.get("event", {})
                if e.get("type") != "flag_set" or e.get("flag") not in idx.flags:
                    errors.append(f"{evw}: event must be flag_set with a known flag")
                if not isinstance(ev.get("delta"), int):
                    errors.append(f"{evw}: delta must be an integer")
        ap = c.get("approval", {})
        if not isinstance(ap.get("leave_threshold"), int) or "leave_flag" not in ap:
            errors.append(f"{cw}.approval: leave_threshold (int) and leave_flag (nullable) are required")
        elif ap["leave_flag"] is not None and ap["leave_flag"] not in idx.flags:
            errors.append(f"{cw}.approval: unknown leave_flag {ap['leave_flag']!r}")
        if not c.get("banter"):
            errors.append(f"{cw}: at least one banter exchange is required")
        for j, bn in enumerate(c.get("banter", [])):
            bw = f"{cw}.banter[{j}]"
            if bn.get("with") not in idx.companions or bn.get("with") == c.get("id"):
                errors.append(f"{bw}: 'with' must be another companion")
            if bn.get("where", {}).get("zone_id") not in idx.zones:
                errors.append(f"{bw}: unknown zone")
            for k, ln in enumerate(bn.get("lines", [])):
                if ln.get("speaker") not in speakers:
                    errors.append(f"{bw}.lines[{k}]: unknown speaker {ln.get('speaker')!r}")
    return errors


def check_zones(mod: Mod, idx: Index) -> List[str]:
    errors: List[str] = []
    zones = mod.zones()
    if len(zones) != 5:
        errors.append(f"zones/: exactly five zone files are required, found {len(zones)}")
    types_seen: Set[str] = set()
    for rel, z in zones.items():
        for key, typ in (("id", str), ("name", str), ("module_id", str), ("biome_id", str), ("themes", list),
                         ("grid", dict), ("ambience", dict), ("connected_zones", list), ("spawn_points", list),
                         ("structures", list), ("props", list), ("npcs", list), ("triggers", list)):
            require(z, key, typ, rel, errors)
        if "seed_override" not in z:
            errors.append(f"{rel}: seed_override is required (may be null)")
        elif z["seed_override"] is not None and not isinstance(z["seed_override"], int):
            errors.append(f"{rel}: seed_override must be an integer or null")
        zid = z.get("id")
        if z.get("module_id") not in idx.modules:
            errors.append(f"{rel}: unknown module {z.get('module_id')!r}")
        elif idx.modules[z["module_id"]].get("zone_id") != zid:
            errors.append(f"{rel}: module {z['module_id']} does not point back to this zone")
        if z.get("biome_id") not in idx.biomes:
            errors.append(f"{rel}: unknown biome {z.get('biome_id')!r}")
        grid = z.get("grid", {})
        gw, gh = grid.get("width"), grid.get("height")
        if not (isinstance(gw, int) and isinstance(gh, int) and 16 <= gw <= 128 and 16 <= gh <= 128):
            errors.append(f"{rel}: grid width/height must be integers 16..128")
        if grid.get("tile_ft") != 5:
            errors.append(f"{rel}: grid.tile_ft must be 5 (SRD grid)")
        amb = z.get("ambience", {})
        if amb.get("audio_asset_id") not in idx.asset_keys:
            errors.append(f"{rel}: ambience audio {amb.get('audio_asset_id')!r} not in asset_licenses.json")
        for v in amb.get("vfx_asset_ids", []):
            if v not in idx.asset_keys:
                errors.append(f"{rel}: ambience vfx {v!r} not in asset_licenses.json")
        for other in z.get("connected_zones", []):
            if other not in idx.zones:
                errors.append(f"{rel}: connected zone {other!r} unknown")
            elif zid not in idx.zones[other].get("connected_zones", []):
                errors.append(f"{rel}: connection to {other} is not reciprocated")
        sps = idx.spawn_points.get(zid, set())
        kinds_here: Set[str] = set()
        for i, sp in enumerate(z.get("spawn_points", [])):
            sw = f"{rel}:spawn_points[{i}]"
            if sp.get("kind") not in SPAWN_KINDS:
                errors.append(f"{sw}: kind must be one of {sorted(SPAWN_KINDS)}")
            kinds_here.add(sp.get("kind"))
            x, y = sp.get("x"), sp.get("y")
            if not (isinstance(x, int) and isinstance(y, int) and isinstance(gw, int) and isinstance(gh, int) and 0 <= x < gw and 0 <= y < gh):
                errors.append(f"{sw}: ({x}, {y}) outside grid {gw}x{gh}")
        if "portal" not in kinds_here:
            errors.append(f"{rel}: at least one portal spawn point is required")
        if "encounter" not in kinds_here:
            errors.append(f"{rel}: at least one encounter spawn point is required")
        for i, s in enumerate(z.get("structures", [])):
            sw = f"{rel}:structures[{i}]"
            for key in ("id", "name", "at", "ac", "hp", "count", "breach_rule"):
                if key not in s:
                    errors.append(f"{sw}: missing '{key}'")
            if s.get("at") not in sps:
                errors.append(f"{sw}: unknown spawn point {s.get('at')!r}")
        for i, p in enumerate(z.get("props", [])):
            pw = f"{rel}:props[{i}]"
            if p.get("asset_id") not in idx.asset_keys:
                errors.append(f"{pw}: asset {p.get('asset_id')!r} not in asset_licenses.json")
            if not (isinstance(p.get("x"), int) and isinstance(p.get("y"), int) and isinstance(gw, int) and 0 <= p["x"] < gw and 0 <= p["y"] < gh):
                errors.append(f"{pw}: outside grid")
            if not p.get("label"):
                errors.append(f"{pw}: label is required")
        if not z.get("npcs"):
            errors.append(f"{rel}: at least one npc is required")
        for i, n in enumerate(z.get("npcs", [])):
            nw = f"{rel}:npcs[{i}]"
            for key in ("id", "name", "role", "faction_id", "companion_id", "stat_block", "at", "portrait_asset_id", "dialogue_beats"):
                if key not in n:
                    errors.append(f"{nw}: missing '{key}' (nullable keys must still be present)")
            if n.get("faction_id") is not None and n.get("faction_id") not in idx.factions:
                errors.append(f"{nw}: unknown faction {n.get('faction_id')!r}")
            if n.get("companion_id") is not None:
                if n["companion_id"] not in idx.companions:
                    errors.append(f"{nw}: unknown companion {n['companion_id']!r}")
                elif idx.companions[n["companion_id"]].get("npc_id") != n.get("id"):
                    errors.append(f"{nw}: companion {n['companion_id']} does not point back to this npc")
            if n.get("stat_block") is not None and n.get("stat_block") not in idx.stat_blocks:
                errors.append(f"{nw}: unknown stat block {n.get('stat_block')!r}")
            if n.get("at") not in sps:
                errors.append(f"{nw}: unknown spawn point {n.get('at')!r}")
            if n.get("portrait_asset_id") is not None and n.get("portrait_asset_id") not in idx.asset_keys:
                errors.append(f"{nw}: portrait {n.get('portrait_asset_id')!r} not in asset_licenses.json")
            if not n.get("dialogue_beats"):
                errors.append(f"{nw}: at least one dialogue beat is required")
            for j, b in enumerate(n.get("dialogue_beats", [])):
                if not b.get("id") or not b.get("text"):
                    errors.append(f"{nw}.dialogue_beats[{j}]: id and text are required")
                if "condition" not in b:
                    errors.append(f"{nw}.dialogue_beats[{j}]: condition is required (may be null)")
                else:
                    _check_condition(b["condition"], idx, f"{nw}.dialogue_beats[{j}].condition", errors)
        for i, v in enumerate(z.get("visiting_npcs", [])):
            vw = f"{rel}:visiting_npcs[{i}]"
            if v.get("npc_id") not in idx.npcs:
                errors.append(f"{vw}: unknown npc {v.get('npc_id')!r}")
            elif idx.npcs[v["npc_id"]] == zid:
                errors.append(f"{vw}: {v['npc_id']} already lives in this zone")
            if v.get("at") not in sps:
                errors.append(f"{vw}: unknown spawn point {v.get('at')!r}")
            _check_condition(v.get("condition"), idx, f"{vw}.condition", errors)
        zone_npcs = {n.get("id") for n in z.get("npcs", [])}
        talked: Set[str] = set()
        for i, t in enumerate(z.get("triggers", [])):
            tw = f"{rel}:triggers[{i}]({t.get('id')})"
            for key in ("id", "type", "at", "once", "conditions", "payload", "effects"):
                if key not in t:
                    errors.append(f"{tw}: missing '{key}'")
            ttype = t.get("type")
            if ttype not in TRIGGER_TYPES:
                errors.append(f"{tw}: unknown trigger type {ttype!r}")
                continue
            types_seen.add(ttype)
            if t.get("at") not in sps:
                errors.append(f"{tw}: unknown spawn point {t.get('at')!r}")
            if not isinstance(t.get("once"), bool):
                errors.append(f"{tw}: once must be a boolean")
            for j, cond in enumerate(t.get("conditions", [])):
                _check_condition(cond, idx, f"{tw}.conditions[{j}]", errors)
            for j, eff in enumerate(t.get("effects", [])):
                _check_effect(eff, idx, f"{tw}.effects[{j}]", errors)
            p = t.get("payload", {})
            if ttype == "talk":
                if p.get("npc_id") not in zone_npcs:
                    errors.append(f"{tw}: talk npc {p.get('npc_id')!r} is not in this zone")
                talked.add(p.get("npc_id"))
            elif ttype in ("chest", "loot"):
                if p.get("loot_table_id") not in idx.loot_tables:
                    errors.append(f"{tw}: unknown loot table {p.get('loot_table_id')!r}")
                if ttype == "chest":
                    for key in ("locked", "key_item_id", "lock_dc"):
                        if key not in p:
                            errors.append(f"{tw}: chest payload needs '{key}'")
                    if p.get("locked") and p.get("key_item_id") is None and p.get("lock_dc") is None:
                        errors.append(f"{tw}: a locked chest needs key_item_id or lock_dc")
                    if p.get("key_item_id") is not None and p["key_item_id"] not in idx.items:
                        errors.append(f"{tw}: unknown key item {p['key_item_id']!r}")
            elif ttype == "door":
                for key in ("target_spawn_point", "locked", "key_item_id", "lock_dc"):
                    if key not in p:
                        errors.append(f"{tw}: door payload needs '{key}'")
                if p.get("target_spawn_point") not in sps:
                    errors.append(f"{tw}: door target {p.get('target_spawn_point')!r} not in this zone")
                if p.get("locked") and p.get("key_item_id") is None and p.get("lock_dc") is None and not p.get("sealed"):
                    errors.append(f"{tw}: a locked door needs key_item_id, lock_dc, or sealed: true")
                if p.get("sealed") and not p.get("sealed_text"):
                    errors.append(f"{tw}: a sealed door needs sealed_text")
                if p.get("key_item_id") is not None and p["key_item_id"] not in idx.items:
                    errors.append(f"{tw}: unknown key item {p['key_item_id']!r}")
            elif ttype == "portal":
                tz = p.get("target_zone_id")
                if tz not in idx.zones:
                    errors.append(f"{tw}: unknown target zone {tz!r}")
                else:
                    if tz not in z.get("connected_zones", []):
                        errors.append(f"{tw}: portal target {tz} is not in connected_zones")
                    if p.get("target_spawn_point") not in idx.spawn_points.get(tz, set()):
                        errors.append(f"{tw}: unknown target spawn point {p.get('target_spawn_point')!r} in {tz}")
            elif ttype in ("ambush", "encounter"):
                eid = p.get("encounter_id")
                if eid not in idx.encounters:
                    errors.append(f"{tw}: unknown encounter {eid!r}")
                else:
                    enc = idx.encounters[eid]
                    if enc.get("zone_id") != zid:
                        errors.append(f"{tw}: encounter {eid} belongs to zone {enc.get('zone_id')!r}")
                    if enc.get("spawn_point") != t.get("at"):
                        errors.append(f"{tw}: encounter {eid} spawns at {enc.get('spawn_point')!r}, trigger is at {t.get('at')!r}")
                    if ttype == "ambush":
                        if not enc.get("flags", {}).get("ambush"):
                            errors.append(f"{tw}: ambush trigger on an encounter without the ambush flag")
                        if not isinstance(p.get("perception_dc"), int):
                            errors.append(f"{tw}: ambush needs integer perception_dc")
                        if enc.get("ambush", {}).get("perception_dc") != p.get("perception_dc"):
                            errors.append(f"{tw}: perception_dc differs from the encounter's ambush block")
            elif ttype == "weir_protection":
                for key in ("encounter_id", "structure_id", "breach_flag", "protected_flag"):
                    if key not in p:
                        errors.append(f"{tw}: weir_protection payload needs '{key}'")
                if p.get("structure_id") not in idx.structures.get(zid, set()):
                    errors.append(f"{tw}: unknown structure {p.get('structure_id')!r}")
                eid = p.get("encounter_id")
                if eid not in idx.encounters:
                    errors.append(f"{tw}: unknown encounter {eid!r}")
                else:
                    wp = idx.encounters[eid].get("weir_protection")
                    if not wp:
                        errors.append(f"{tw}: encounter {eid} has no weir_protection block")
                    else:
                        if wp.get("structure_id") != p.get("structure_id"):
                            errors.append(f"{tw}: structure differs from encounter weir_protection")
                        if wp.get("breach_flag") != p.get("breach_flag") or wp.get("protected_flag") != p.get("protected_flag"):
                            errors.append(f"{tw}: breach/protected flags differ from encounter weir_protection")
                for key in ("breach_flag", "protected_flag"):
                    if p.get(key) is not None and p.get(key) not in idx.flags:
                        errors.append(f"{tw}: unknown flag {p.get(key)!r}")
        untalked = zone_npcs - talked
        if untalked:
            errors.append(f"{rel}: npcs with no talk trigger: {sorted(untalked)}")
        # every encounter in this zone must be started by a trigger
        started = {t.get("payload", {}).get("encounter_id") for t in z.get("triggers", []) if t.get("type") in ("ambush", "encounter")}
        for eid, e in idx.encounters.items():
            if e.get("zone_id") == zid and eid not in started:
                errors.append(f"{rel}: encounter {eid} has no ambush or encounter trigger in this zone")
        # ambush-flagged encounters must be started by an ambush trigger
        for t in z.get("triggers", []):
            if t.get("type") == "encounter":
                enc = idx.encounters.get(t.get("payload", {}).get("encounter_id"), {})
                if enc.get("flags", {}).get("ambush"):
                    errors.append(f"{rel}: encounter {enc.get('id')} is flagged ambush but started by a plain encounter trigger")
    missing_types = TRIGGER_TYPES - types_seen
    if missing_types:
        errors.append(f"zones/: trigger types never used anywhere: {sorted(missing_types)}")
    return errors


def check_biomes(mod: Mod, idx: Index) -> List[str]:
    errors: List[str] = []
    biomes = mod.biomes()
    expected = {"river_gorge", "cliff_town", "moss_grove", "limestone_quarry", "brass_vault"}
    if set(idx.biomes) != expected:
        errors.append(f"biomes/: biome ids must be exactly {sorted(expected)}, found {sorted(idx.biomes)}")
    used_by_zone = {z.get("biome_id") for z in idx.zones.values()}
    for rel, b in biomes.items():
        for key, typ in (("id", str), ("name", str), ("themes", list), ("description", str), ("palette", dict),
                         ("terrain", dict), ("props", dict), ("cover_rules", dict), ("elevation_rules", dict),
                         ("water_rules", dict), ("road_rules", dict), ("seed", dict)):
            require(b, key, typ, rel, errors)
        if b.get("id") not in used_by_zone:
            errors.append(f"{rel}: biome is not used by any zone")
        pal = b.get("palette", {})
        if set(pal.keys()) != {"primary", "secondary", "accent", "water", "shadow", "highlight"}:
            errors.append(f"{rel}: palette must have exactly primary, secondary, accent, water, shadow, highlight")
        for k, v in pal.items():
            if not HEX_RE.match(str(v)):
                errors.append(f"{rel}: palette.{k} {v!r} is not #rrggbb")
        terr = b.get("terrain", {})
        tiles = terr.get("tiles", {})
        weights = terr.get("weights", {})
        if not tiles:
            errors.append(f"{rel}: terrain.tiles must not be empty")
        for tkey, asset in tiles.items():
            if asset not in idx.asset_keys:
                errors.append(f"{rel}: terrain tile {tkey} asset {asset!r} not in asset_licenses.json")
        if set(weights.keys()) != set(tiles.keys()):
            errors.append(f"{rel}: terrain.weights keys must equal terrain.tiles keys")
        total = sum(v for v in weights.values() if isinstance(v, (int, float)))
        if abs(total - 1.0) > 0.001:
            errors.append(f"{rel}: terrain weights sum to {total:.3f}, must be 1.000")
        for lst in ("difficult_terrain", "impassable"):
            for tkey in terr.get(lst, []):
                if tkey not in tiles:
                    errors.append(f"{rel}: terrain.{lst} names unknown terrain {tkey!r}")
        props = b.get("props", {})
        if not isinstance(props.get("density_per_100_tiles"), (int, float)) or props["density_per_100_tiles"] < 0:
            errors.append(f"{rel}: props.density_per_100_tiles must be a non-negative number")
        if not isinstance(props.get("min_spacing_tiles"), int):
            errors.append(f"{rel}: props.min_spacing_tiles must be an integer")
        pset = props.get("set", [])
        if not pset:
            errors.append(f"{rel}: props.set must not be empty")
        ptotal = 0.0
        for i, p in enumerate(pset):
            pw = f"{rel}:props.set[{i}]"
            if p.get("asset_id") not in idx.asset_keys:
                errors.append(f"{pw}: asset {p.get('asset_id')!r} not in asset_licenses.json")
            if p.get("cover") not in COVER_KINDS:
                errors.append(f"{pw}: cover must be one of {sorted(COVER_KINDS)}")
            for tkey in p.get("on_terrain", []):
                if tkey not in tiles:
                    errors.append(f"{pw}: on_terrain names unknown terrain {tkey!r}")
            if isinstance(p.get("weight"), (int, float)):
                ptotal += p["weight"]
            else:
                errors.append(f"{pw}: weight must be a number")
        if pset and abs(ptotal - 1.0) > 0.001:
            errors.append(f"{rel}: prop weights sum to {ptotal:.3f}, must be 1.000")
        cover = b.get("cover_rules", {})
        if set(cover.keys()) != {"half", "three_quarters", "full"}:
            errors.append(f"{rel}: cover_rules must have exactly half, three_quarters, full")
        for kind, sources in cover.items():
            for s in sources:
                if s.startswith("core.") and s not in idx.asset_keys:
                    errors.append(f"{rel}: cover_rules.{kind} asset {s!r} not in asset_licenses.json")
        el = b.get("elevation_rules", {})
        for key in ("levels", "step_ft", "max_slope_per_tile", "cliff_edges", "high_ground_bias", "high_ground_terrain", "low_ground_terrain"):
            if key not in el:
                errors.append(f"{rel}: elevation_rules missing '{key}'")
        if not (isinstance(el.get("levels"), int) and 1 <= el["levels"] <= 8):
            errors.append(f"{rel}: elevation_rules.levels must be an integer 1..8")
        if el.get("step_ft") not in (5, 10):
            errors.append(f"{rel}: elevation_rules.step_ft must be 5 or 10")
        if not (isinstance(el.get("high_ground_bias"), (int, float)) and 0 <= el["high_ground_bias"] <= 1):
            errors.append(f"{rel}: elevation_rules.high_ground_bias must be in [0, 1]")
        for lst in ("high_ground_terrain", "low_ground_terrain"):
            for tkey in el.get(lst, []):
                if tkey not in tiles:
                    errors.append(f"{rel}: elevation_rules.{lst} names unknown terrain {tkey!r}")
        wr = b.get("water_rules", {})
        for key in ("shallow_is_difficult_terrain", "deep_requires_swim", "current_direction", "current_push_ft", "flood_capable", "flood_fills_terrain"):
            if key not in wr:
                errors.append(f"{rel}: water_rules missing '{key}'")
        if wr.get("current_direction") not in {"none", "north", "south", "east", "west"}:
            errors.append(f"{rel}: water_rules.current_direction must be none/north/south/east/west")
        if not isinstance(wr.get("current_push_ft"), int) or wr["current_push_ft"] % 5 != 0:
            errors.append(f"{rel}: water_rules.current_push_ft must be a multiple of 5")
        for tkey in wr.get("flood_fills_terrain", []):
            if tkey not in tiles:
                errors.append(f"{rel}: water_rules.flood_fills_terrain names unknown terrain {tkey!r}")
        rr = b.get("road_rules", {})
        for key in ("enabled", "width_tiles", "terrain", "connects_spawn_points", "curviness", "avoid_terrain"):
            if key not in rr:
                errors.append(f"{rel}: road_rules missing '{key}'")
        if rr.get("terrain") not in tiles:
            errors.append(f"{rel}: road_rules.terrain {rr.get('terrain')!r} is not a terrain key")
        if not (isinstance(rr.get("curviness"), (int, float)) and 0 <= rr["curviness"] <= 1):
            errors.append(f"{rel}: road_rules.curviness must be in [0, 1]")
        for tkey in rr.get("avoid_terrain", []):
            if tkey not in tiles:
                errors.append(f"{rel}: road_rules.avoid_terrain names unknown terrain {tkey!r}")
        seed = b.get("seed", {})
        if not isinstance(seed.get("default"), int) or not 0 <= seed["default"] < 2 ** 32:
            errors.append(f"{rel}: seed.default must be an integer in [0, 2^32)")
        if seed.get("hash") != "fnv1a32" or seed.get("rng") != "pcg32":
            errors.append(f"{rel}: seed.hash must be fnv1a32 and seed.rng must be pcg32")
        if seed.get("chunk_size_tiles") != 16:
            errors.append(f"{rel}: seed.chunk_size_tiles must be 16")
        if "fnv1a32(biome_id" not in str(seed.get("derivation", "")):
            errors.append(f"{rel}: seed.derivation must document the fnv1a32 formula")
    return errors


def check_flags_and_items(mod: Mod, idx: Index) -> List[str]:
    """Every declared flag is both set somewhere and read somewhere; every key item is granted."""
    errors: List[str] = []
    set_flags: Set[str] = set()
    read_flags: Set[str] = set()
    granted_items: Set[str] = set()
    read_items: Set[str] = set()
    for d in walk_dicts([mod.get(k) for k in mod.files]):
        t = d.get("type")
        if t == "set_flag" and "flag" in d:
            set_flags.add(d["flag"])
        if t in ("flag_set", "flag_unset") and "flag" in d:
            read_flags.add(d["flag"])
        if t == "grant_item" and "item_id" in d:
            granted_items.add(d["item_id"])
        if t == "item_held" and "item_id" in d:
            read_items.add(d["item_id"])
        for key in ("flags_set", "on_defeat_flags_set"):
            for f in d.get(key, []) or []:
                set_flags.add(f)
        for key in ("breach_flag", "protected_flag", "stop_flag", "flag_on_entry", "recruit_flag", "completion_flag", "leave_flag"):
            if isinstance(d.get(key), str):
                set_flags.add(d[key])
        for key in ("weir_damaged_flag", "slow_if_flag", "skip_if_flag", "requires_flag"):
            if isinstance(d.get(key), str):
                read_flags.add(d[key])
        if "items" in d and isinstance(d.get("items"), list) and "loot_table_id" in d:
            granted_items.update(x for x in d["items"] if isinstance(x, str))
        if isinstance(d.get("key_item_id"), str):
            read_items.add(d["key_item_id"])
        if isinstance(d.get("requires_item_id"), str):
            read_items.add(d["requires_item_id"])
    for f in sorted(idx.flags):
        if f not in set_flags:
            errors.append(f"campaign.json: flag '{f}' is declared but nothing ever sets it")
        if f not in read_flags:
            errors.append(f"campaign.json: flag '{f}' is declared but nothing ever reads it")
    for f in sorted(set_flags | read_flags):
        if f not in idx.flags:
            errors.append(f"flag '{f}' is used but not declared in campaign.json story_flags")
    for it in sorted(idx.items):
        if it not in granted_items:
            errors.append(f"campaign.json: key item '{it}' is never granted")
    for it in sorted(read_items):
        if it not in idx.items:
            errors.append(f"item '{it}' is required somewhere but not declared in campaign.json key_items")
    return errors


def check_assets(mod: Mod, idx: Index) -> List[str]:
    errors: List[str] = []
    assets = mod.get("asset_licenses.json")
    if not isinstance(assets, dict):
        return ["asset_licenses.json: must be a JSON object"]
    w = "asset_licenses.json"
    for key, typ in (("policy", dict), ("core_pack_references", list), ("original_assets", list),
                     ("optional_new_art_candidates", list), ("binary_files_in_repo", list)):
        require(assets, key, typ, w, errors)
    for i, r in enumerate(assets.get("core_pack_references", [])):
        rw = f"{w}:core_pack_references[{i}]"
        if not str(r.get("key", "")).startswith("core."):
            errors.append(f"{rw}: core pack keys must start with 'core.'")
        for key in ("kind", "usage"):
            if not r.get(key):
                errors.append(f"{rw}: '{key}' is required")
    for i, c in enumerate(assets.get("optional_new_art_candidates", [])):
        cw = f"{w}:optional_new_art_candidates[{i}]"
        for key in ("id", "kind", "description", "approval", "fallback_key", "file", "priority"):
            if key not in c:
                errors.append(f"{cw}: missing '{key}'")
        if c.get("approval") not in set(assets.get("policy", {}).get("approval_states", [])):
            errors.append(f"{cw}: approval {c.get('approval')!r} is not an allowed state")
        if c.get("approval") != "ONEOFF APPROVED" and c.get("file") is not None:
            errors.append(f"{cw}: a candidate that is not ONEOFF APPROVED must have file: null")
        if c.get("fallback_key") not in idx.asset_keys or not str(c.get("fallback_key", "")).startswith("core."):
            errors.append(f"{cw}: fallback_key must be a core pack key in this manifest")
    for i, o in enumerate(assets.get("original_assets", [])):
        ow = f"{w}:original_assets[{i}]"
        if o.get("origin") != "original":
            errors.append(f"{ow}: origin must be 'original'")
        if o.get("license") not in {"MIT", "CC-BY-4.0"}:
            errors.append(f"{ow}: license must be MIT or CC-BY-4.0")
        if o.get("approval") != "ONEOFF APPROVED":
            errors.append(f"{ow}: committed original assets must be ONEOFF APPROVED")
        if not o.get("file"):
            errors.append(f"{ow}: file path is required")
    # Every referenced asset id anywhere resolves.
    referenced: Set[str] = set()
    for rel, data in mod.files.items():
        if rel == "asset_licenses.json":
            continue
        for d in walk_dicts(data):
            for key in ("asset_id", "fallback_asset_id", "portrait_asset_id", "audio_asset_id"):
                if isinstance(d.get(key), str):
                    referenced.add(d[key])
            for v in d.get("vfx_asset_ids", []) or []:
                if isinstance(v, str):
                    referenced.add(v)
    for a in sorted(referenced):
        if a not in idx.asset_keys:
            errors.append(f"asset '{a}' is referenced but not listed in asset_licenses.json")
    # Candidates may only be used as optional visuals with a fallback.
    for rel, data in mod.files.items():
        for d in walk_dicts(data):
            for key in ("asset_id", "portrait_asset_id", "audio_asset_id"):
                a = d.get(key)
                if isinstance(a, str) and a in idx.candidate_assets:
                    if key != "asset_id" or "fallback_asset_id" not in d:
                        errors.append(f"{rel}: candidate asset '{a}' used without a fallback_asset_id")
                    elif d["fallback_asset_id"] not in idx.asset_keys or d["fallback_asset_id"] in idx.candidate_assets:
                        errors.append(f"{rel}: fallback for '{a}' must be a manifested non-candidate key")
    # Binary files on disk must be manifested.
    manifested_files = {o.get("file") for o in assets.get("original_assets", [])} | set(assets.get("binary_files_in_repo", []))
    for dirpath, dirnames, filenames in os.walk(mod.root):
        dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__"}]
        for name in filenames:
            ext = os.path.splitext(name)[1].lower()
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, mod.root)
            if ext in BINARY_EXTENSIONS and rel not in manifested_files:
                errors.append(f"{rel}: binary asset is not listed in asset_licenses.json")
            if ext not in BINARY_EXTENSIONS:
                try:
                    with open(full, "rb") as fh:
                        chunk = fh.read(4096)
                    if b"\x00" in chunk and rel not in manifested_files:
                        errors.append(f"{rel}: file contains binary data and is not manifested")
                except OSError:
                    pass
    for f in sorted(manifested_files):
        if f and not os.path.exists(os.path.join(mod.root, f)):
            errors.append(f"{w}: manifested file '{f}' does not exist")
    return errors


def check_hygiene(mod: Mod, idx: Index) -> List[str]:
    """Third-party IP names, placeholder markers, and mind-demon anatomy terms."""
    errors: List[str] = []
    ip_patterns = [(term, word_regex(term)) for term in THIRD_PARTY_IP_TERMS]
    placeholder_patterns = [re.compile(p, re.IGNORECASE) for p in PLACEHOLDER_PATTERNS]
    for rel, text in mod.raw.items():
        for term, pat in ip_patterns:
            if pat.search(text):
                errors.append(f"{rel}: contains third-party IP term '{term}'")
        for pat in placeholder_patterns:
            m = pat.search(text)
            if m:
                errors.append(f"{rel}: contains placeholder marker '{m.group(0)}'")
    # Retired display names: every non-id string in JSON, and markdown prose
    # with code spans, fenced blocks, and URLs removed.
    retired = [(term, word_regex(term)) for term in RETIRED_DISPLAY_NAMES]
    for rel, data in mod.files.items():
        for path, text in walk_strings(data):
            if ID_LIKE_RE.match(text):
                continue
            for term, pat in retired:
                if pat.search(text):
                    errors.append(f"{rel}: retired display name '{term}' at {path}")
    for rel in CONTENT_DOCS:
        text = mod.raw.get(rel)
        if text is None:
            continue
        prose = MD_URL_RE.sub(" ", MD_CODE_RE.sub(" ", text))
        for term, pat in retired:
            if pat.search(prose):
                errors.append(f"{rel}: retired display name '{term}' in documentation prose")
    # Mind demon scope: any dict with theme == mind_demon, or 'mind_demon' in its
    # themes/tags, and everything nested under it. Also every encounter whose
    # enemies include an original (mind demon) stat block.
    banned = [(term, word_regex(term)) for term in MIND_DEMON_BANNED_TERMS]
    scoped: List[Tuple[str, Any]] = []
    for rel, data in mod.files.items():
        for d in walk_dicts(data):
            if d.get("theme") == "mind_demon" or "mind_demon" in (d.get("themes") or []) or "mind_demon" in (d.get("tags") or []):
                scoped.append((rel, d))
    mind_blocks = {sid for sid, sb in idx.stat_blocks.items() if sb.get("kind") == "original"}
    for eid, e in idx.encounters.items():
        blocks = {en.get("stat_block") for en in e.get("enemies", [])}
        for wv in e.get("waves", []):
            blocks |= {en.get("stat_block") for en in wv.get("enemies", [])}
        if blocks & mind_blocks:
            scoped.append(("encounters.json", e))
    if not scoped:
        errors.append("hygiene: no mind demon content found to scan (expected the vault, its biome, the antagonists, and the original stat blocks)")
    seen_hits: Set[Tuple[str, str, str]] = set()
    for rel, d in scoped:
        for path, s in walk_strings(d):
            for term, pat in banned:
                if pat.search(s):
                    key = (rel, path, term)
                    if key not in seen_hits:
                        seen_hits.add(key)
                        errors.append(f"{rel}: mind demon text at {path} uses banned term '{term}'")
    return errors


def check_docs(mod: Mod) -> List[str]:
    errors: List[str] = []
    for rel in ("README.md", "API.md", "ASSETS.md", "LICENSE"):
        if not os.path.exists(os.path.join(mod.root, rel)):
            errors.append(f"{rel}: required documentation file is missing")
    readme = mod.raw.get("README.md", "")
    for needle in ("SRD 5.2.1", "CC-BY-4.0", "MIT", "enabled_by_default", "Alder Weir"):
        if needle not in readme:
            errors.append(f"README.md: must mention '{needle}'")
    api = mod.raw.get("API.md", "")
    for needle in ("mod.json", "campaign.json", "modules.json", "encounters.json", "companion_stories.json", "zones/", "biomes/", "fnv1a32", "weir_protection"):
        if needle not in api:
            errors.append(f"API.md: must document '{needle}'")
    assets_doc = mod.raw.get("ASSETS.md", "")
    for needle in ("asset_licenses.json", "ONEOFF APPROVED"):
        if needle not in assets_doc:
            errors.append(f"ASSETS.md: must mention '{needle}'")
    lic_path = os.path.join(mod.root, "LICENSE")
    if os.path.exists(lic_path):
        with open(lic_path, "r", encoding="utf-8") as fh:
            lic = fh.read()
        if "MIT License" not in lic or "SRD 5.2.1" not in lic or "Creative Commons Attribution 4.0" not in lic:
            errors.append("LICENSE: must carry both the MIT license and the SRD 5.2.1 CC-BY-4.0 notice")
    return errors


# --------------------------------------------------------------------------
# Driver
# --------------------------------------------------------------------------

CHECKS = [
    ("parse", lambda mod, idx: check_parse(mod)),
    ("manifest", lambda mod, idx: check_manifest(mod)),
    ("file_headers", lambda mod, idx: check_file_headers(mod)),
    ("unique_ids", lambda mod, idx: check_unique_ids(mod)),
    ("campaign", check_campaign),
    ("factions", check_factions),
    ("modules", check_modules),
    ("encounters", check_encounters),
    ("companions", check_companions),
    ("zones", check_zones),
    ("biomes", check_biomes),
    ("flags_and_items", check_flags_and_items),
    ("assets", check_assets),
    ("hygiene", check_hygiene),
    ("docs", lambda mod, idx: check_docs(mod)),
]


def run_all(root: str) -> Dict[str, List[str]]:
    mod = Mod(root)
    results: Dict[str, List[str]] = {}
    if mod.parse_errors:
        results["parse"] = list(mod.parse_errors)
        return results
    idx = Index(mod)
    for name, fn in CHECKS:
        try:
            results[name] = fn(mod, idx)
        except Exception as exc:  # a crash in a check is itself a validation failure
            results[name] = [f"{name}: validator crashed: {type(exc).__name__}: {exc}"]
    return results


def summarize(mod: Mod) -> Dict[str, int]:
    idx = Index(mod)
    return {
        "modules": len(idx.modules),
        "encounters": len(idx.encounters),
        "companions": len(idx.companions),
        "factions": len(idx.factions),
        "endings": len(idx.endings),
        "zones": len(idx.zones),
        "biomes": len(idx.biomes),
        "npcs": len(idx.npcs),
        "triggers": sum(len(z.get("triggers", [])) for z in idx.zones.values()),
        "story_flags": len(idx.flags),
        "key_items": len(idx.items),
        "stat_blocks": len(idx.stat_blocks),
        "loot_tables": len(idx.loot_tables),
        "asset_keys": len(idx.asset_keys),
    }


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    default_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser.add_argument("--root", default=default_root, help="mod root directory (default: repository root)")
    args = parser.parse_args(argv)
    results = run_all(args.root)
    total = 0
    for name, _ in CHECKS:
        errs = results.get(name)
        if errs is None:
            continue
        status = "ok" if not errs else f"{len(errs)} error(s)"
        print(f"[{name:16s}] {status}")
        for e in errs:
            print(f"    - {e}")
        total += len(errs)
    if "parse" in results and results["parse"]:
        print("Parse errors stop the remaining checks.")
    if total == 0:
        counts = summarize(Mod(args.root))
        print("Content summary: " + ", ".join(f"{k}={v}" for k, v in counts.items()))
        print("VALIDATION PASSED")
        return 0
    print(f"VALIDATION FAILED with {total} error(s)")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
