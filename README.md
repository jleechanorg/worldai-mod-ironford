# Alder Weir — Free Community Mod (SRD 5.2.1)

An original, open-source, Act-1-scale tactical RPG campaign for **WorldAI Battler**, built strictly on **SRD 5.2.1 (CC-BY-4.0)** mechanics with **100% original** characters, factions, story, maps, and art plans.

A river ferry wrecks below the cliffside mill town of Alder during the spring thaw. A buried brass flood-gate under the gorge begins to hum. Three factions race for the grove, the quarry, and the sluice. A party of four climbs from level 1 to level 5 across five hubs, sixteen tactical encounters, three infiltration routes, four companion arcs, and three endings.

## Quickstart

```bash
git clone https://github.com/jleechanorg/worldai-mod-ironford.git
cd worldai-mod-ironford
python3 scripts/validate_mod.py
python3 -m unittest discover -s tests -v
```

The validator needs only the Python 3 standard library. It must print `VALIDATION PASSED` before any change is merged.

## Install

1. Copy this folder into `mods/ironford/` of a compatible WorldAI Battler build.
2. In the mod selection screen, enable `ironford-srd-act1` (the mod id is an internal key and does not change with the display name). The mod ships with `enabled_by_default: false` and does not load until you turn it on.
3. Start a new campaign and choose one of the three starting hooks from `campaign.json`.

The mod is data-only. It contains no executable game code and no binary art or audio. Everything visual and audible is referenced by key into the core WorldAI Battler asset packs (see [`ASSETS.md`](./ASSETS.md)).

## Repository Layout

| Path | What it holds |
|---|---|
| `mod.json` | Mod manifest (`schema_version: 1`, `enabled_by_default: false`) |
| `campaign.json` | Overview, SRD license metadata, factions, four acts, three endings, starting hooks, story flags, key items, antagonists |
| `modules.json` | The five hub modules: Driftbank, Alder Market & Mill, Reedbank, The Timber Yard, The Drain Works |
| `encounters.json` | Sixteen tactical encounters, the SRD stat-block table, three original mind-demon stat blocks in SRD terms, loot tables |
| `companion_stories.json` | Willem, Peg, Berta, Cedric: builds, recruitment, personal quests, dialogue beats, faction reactions, banter |
| `factions.json` | The Town Militia & Reedbank Wardens, the Barge Men & Goblin War-Bands, the Bank of Ost: standings, triggers, ending effects |
| `zones/*.json` | One data-driven zone per hub: grid, spawn points, NPCs, props, structures, and triggers (talk, chest, door, loot, portal, ambush, encounter, weir_protection) |
| `biomes/*.json` | Five deterministic procedural biome configs: `river_gorge`, `cliff_town`, `moss_grove`, `limestone_quarry`, `brass_vault` |
| `asset_licenses.json` | Asset-reuse manifest: core pack keys referenced, zero binaries committed, optional new-art candidates awaiting approval |
| `API.md` | Complete schema reference for every file above, the trigger contract, the deterministic seed contract, and asset-ID referencing |
| `ASSETS.md` | Asset policy and the new-art candidate list |
| `PLAN.md` | The original design plan and milestone status |
| `scripts/validate_mod.py` | Standard-library validator |
| `tests/test_mod.py` | `unittest` suite that runs every validator check and proves each gate fires on bad data |
| `LICENSE` | MIT License plus the SRD 5.2.1 CC-BY-4.0 attribution notice |

## What the Campaign Contains

- **Levels 1 to 5**, milestone leveling, party of four.
- **Five hubs** with their own biomes and zone files.
- **Sixteen encounters**, each tagged for terrain, cover, and elevation, and flagged as negotiable, stealth, combat, ambush, or boss. Fourteen can be resolved by fighting; seven can be talked down; six can be bypassed with stealth.
- **Three infiltration routes** into The Timber Yard: parley at the gate, the drainage culvert, or the terrace wall.
- **Three endings**: Hold the Weir, Share the Quarry, Break the Seal, selected by story flags and faction standing.
- **Four companions** with personal quests that cross the main plot: a missing escort, a water-stained ledger, a cracked sluice, a hidden key-chart.
- **Rising-water arenas** in the vault whose pace depends on what the party protected earlier.
- **Original mind demons**: The Choirman and its choir wear cracked porcelain-and-brass masks and hollow tuning-fork crowns over ringing bronze ribcages of smooth rigid plates. Their abilities are Called Name, Shatter Note, and Broken Promise, written entirely with SRD saving throws, damage types, and conditions.

## Licensing and Attribution

- **Mechanics:** System Reference Document 5.2.1 by Wizards of the Coast LLC, licensed under the Creative Commons Attribution 4.0 International License (CC-BY-4.0). The required attribution notice is in [`LICENSE`](./LICENSE) and in `campaign.json` under `license.mechanics`.
- **Mod content and structure:** MIT License, Copyright (c) 2026 jleechanorg. See [`LICENSE`](./LICENSE).
- **Core WorldAI Battler assets** are referenced by key only and are not redistributed in this repository.

## Strict Originality Policy

This repository contains zero third-party setting lore, character names, story text, map layouts, or art assets from any commercial computer role-playing game or non-SRD tabletop source. Specifically:

1. Every name, place, faction, character, line of dialogue, and map in this mod is original.
2. Only SRD 5.2.1 species, classes, subclasses, backgrounds, spells, equipment, magic items, monsters, damage types, and conditions are used. The validator keeps allow-lists and fails on anything else.
3. The mind demons are original creatures. Their bodies are porcelain, brass, and bronze plate only. Text about them is scanned for organic-appendage, parasite, and ship vocabulary and fails if any appears.
4. No unfinished-work markers, stand-in text, or unwritten sections are allowed in content files.
5. No binary art or audio may be committed unless it is original, licensed MIT or CC-BY-4.0, and listed in `asset_licenses.json` as approved.

Pull requests that break any of these rules will be declined. Run the validator before opening one.

## Status

| Milestone | Version | Status |
|---|---|---|
| M1 — Manifest & Schema | 0.1.0 | Done |
| M2 — Vertical Slice (Driftbank) | 0.2.0 | Data complete in this repository |
| M3 — Town & Factions | 0.3.0 | Data complete in this repository |
| M4 — Timber Yard | 0.4.0 | Data complete in this repository |
| M5 — Vault Finale | 1.0.0 | Data complete in this repository; end-to-end automated playtest in the game client is pending |

The `mod.json` version stays at `0.1.0` until the pack has been loaded and played through in a WorldAI Battler build. Nothing in this repository has yet been verified inside the game client; the validator proves the data is internally consistent, not that it is fun.

## Contributing

1. Edit the JSON. Keep ids lowercase with underscores.
2. Declare every new story flag in `campaign.json` and make sure something sets it and something reads it.
3. Add any new SRD name you use to the allow-lists in `scripts/validate_mod.py`, after checking it is in SRD 5.2.1.
4. Run `python3 scripts/validate_mod.py` and `python3 -m unittest discover -s tests -v`.
5. Open a pull request against `main`.
