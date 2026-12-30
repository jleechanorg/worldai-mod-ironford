# API — Schema Reference for Alder Weir

This document describes every file the mod ships, field by field, plus the three contracts that tie them together: the **trigger contract**, the **deterministic seed contract**, and **asset-ID referencing**. Everything here is enforced by `scripts/validate_mod.py`; where the validator is stricter than the prose, the validator wins.

## Conventions

- All files are UTF-8 JSON. Every file except `mod.json` has `"schema_version": 1` and a `"file_type"` string.
- Ids are lowercase letters, digits, `_`, `.`, and `-`. Ids are unique across the whole mod (spawn points are unique within their zone; quest stages within their quest).
- Prefixes used by convention: `act_`, `mod_`, `zone_`, `enc_`, `comp_`, `npc_`, `sp_`, `trg_`, `struct_`, `loot_`, `item_`, `quest_`, `stage_`, `beat_`, `route_`, `contract_`, `ft_`, `cw_`, `int_`, `antag_`, `ending_`, `hook_`, `res_`.
- Nullable fields must still be present with the value `null`.
- **Internal ids are stable across display renames.** The mod id `ironford-srd-act1`, the repository name, and ids such as `zone_gravel_bend`, `comp_bramwell`, `millers_watch`, `red_oar_crew`, `brass_guild`, and `the_hollow_cantor` were fixed before the player-facing names were finalised and are kept unchanged so that saves, mod lists, and cross-references do not break. Player-facing names live in `name`, `title`, and text fields and are the only place a rename happens. The validator's hygiene gate rejects any retired display name that appears outside an id-like token.
- A **condition** and an **effect** are small typed objects defined in the Trigger Contract below and reused everywhere.

## `mod.json`

| Field | Type | Rule |
|---|---|---|
| `schema_version` | int | Must be `1` |
| `id` | string | Mod id. `campaign.json.mod_id` must match |
| `name` | string | Display name |
| `version` | string | `MAJOR.MINOR.PATCH` |
| `game_version` | string | Target game version |
| `load_order` | int | Lower loads first |
| `requires`, `conflicts` | string[] | Other mod ids |
| `provides` | string[] | Capability tags, e.g. `story_pack` |
| `enabled_by_default` | bool | Must be `false` |

## `campaign.json` (`file_type: campaign`)

| Field | Type | Rule |
|---|---|---|
| `id`, `title`, `tagline`, `scale` | string | `scale` is `act_1` |
| `mod_id` | string | Equals `mod.json.id` |
| `party` | object | `recommended_size`, `level_start` (1), `level_cap` (5), `leveling` |
| `overview` | object | `premise`, `tone`, `structure`, `player_promise[]` |
| `license.mechanics` | object | `short_name` must be `SRD 5.2.1`, `license_short` must be `CC-BY-4.0`, `attribution_text` must carry the Wizards of the Coast attribution |
| `license.content` | object | `license` must be `MIT`; `copyright`; `originality_statement` |
| `factions` | string[] | Exactly the ids in `factions.json` |
| `companions` | string[] | Exactly the ids in `companion_stories.json` |
| `starting_hooks[]` | object | `id`, `title`, `summary`, `start_zone_id`, `start_spawn_point` (in that zone), `flags_set[]`, `suggested_backgrounds[]` (SRD backgrounds) |
| `acts[]` | object | `id`, `title`, `order` (1..N, no gaps), `modules[]`, `level_range`, `goal`, `key_beats[]`, `exit_condition`. Every module appears in exactly one act and points back with `act_id` |
| `endings[]` | object | Exactly three. `id`, `title`, `priority` (1..3), `summary`, `conditions`, `epilogue[]` (2+ lines), `act_2_setup`, `standing_adjustments[]` |
| `fallback_ending_id` | string | An ending id, used if no ending's conditions match |
| `level_milestones[]` | object | Awards levels 2, 3, 4, 5 in order; each has a `condition` and `note` |
| `story_flags[]` | object | `id`, `description`. The registry of every flag. Every flag must be set somewhere and read somewhere |
| `key_items[]` | object | `id`, `name`, `description`, `owner_companion_id` (nullable). Every item must be granted somewhere |
| `antagonists[]` | object | `id`, `name`, `theme`, `kind`, `stat_block_id`, `appearance`, `lore`, `abilities[]`, `wants`, `offers`. Abilities must be actions of the named stat block. `antag_hollow_cantor` must have exactly Called Name, Shatter Note, Broken Promise |

**Ending selection.** Endings are evaluated in `priority` order at the moment `cantor_defeated` or `sluice_opened` is set; the first whose `conditions` hold is chosen, otherwise `fallback_ending_id`. Each faction's `ending_effects` and the ending's `standing_adjustments` are then applied.

## `factions.json` (`file_type: factions`)

| Field | Type | Rule |
|---|---|---|
| `standing_scale` | object | `min: -100`, `max: 100`, `tiers[]` of five contiguous `{id, label, min, max, effect}` ranges |
| `factions[]` | object | Exactly three |
| `factions[].id`, `name`, `short_name`, `summary` | string | |
| `factions[].color` | string | `#rrggbb` |
| `factions[].goals[]` | string[] | |
| `factions[].home_zone_ids[]` | string[] | Zone ids |
| `factions[].leaders[]` | string[] | NPC ids declared in zones |
| `factions[].starting_standing` | int | |
| `factions[].relations` | object | One int per other faction |
| `factions[].triggers[]` | object | `id`, `event` (`{type: flag_set, flag}` or `{type: encounter_cleared, encounter_id}`), non-zero int `delta`, `note` |
| `factions[].ending_effects` | object | One entry per ending id: `{outcome: best/good/bad/worst, text}` |

## `modules.json` (`file_type: modules`)

Exactly five hub modules.

| Field | Type | Rule |
|---|---|---|
| `id`, `name`, `milestone`, `summary` | string | |
| `order` | int | |
| `act_id` | string | An act in `campaign.json` |
| `zone_id` | string | The zone whose `module_id` is this module |
| `biome_id` | string | Must equal the zone's biome |
| `level_range` | object | `1 <= min <= max <= 5`. Every encounter's `party_level` must fit inside |
| `teaches[]` | string[] | |
| `encounters[]` | string[] | Encounter ids whose `module_id` is this module. Every encounter belongs to exactly one module |
| `companions_available[]` | string[] | Companion ids whose `recruit_zone_id` is this module's zone |
| `unlock_condition`, `completion_condition` | condition | |
| `rest_sites[]` | object | `spawn_point` (in the zone), `rest: short/long`, nullable `condition` |
| `notice_board_contracts[]` | object | Optional. `id`, `title`, `posted_by` (npc), `encounter_id`, `reward_gold`, nullable `completion_flag`, `text` |
| `infiltration_routes[]` | object | Required on `mod_quarry_stockade`, exactly three with `approach` talk, sneak, fight. `id`, `name`, `approach`, `entry_spawn_point`, `encounters[]` (subset of the module's), `requirements` (condition), `flag_on_entry`, `summary` |
| `exits[]` | object | `to_module_id`, `via_portal_trigger` (a portal trigger in this zone whose target zone is that module's zone) |

## `encounters.json` (`file_type: encounters`)

### `design_rules`

`ruleset` is `SRD 5.2.1`. `party_size` is 4. `xp_budget_per_character` maps levels `"1"`..`"5"` to `{low, moderate, high}` XP per character. `difficulty_rule` and `original_stat_block_rule` are prose statements of the two rules below.

### `stat_blocks`

A map from stat block id to a definition.

- `kind: "srd"`: the key is an SRD 5.2.1 stat block name on the validator's allow-list. Fields `cr` and `xp`; `xp` must match the CR.
- `kind: "original"`: an original creature expressed with SRD mechanics. Fields: `name`, `theme` (must be `mind_demon`), `srd_chassis` (an SRD stat block that supplies AC, HP, Speed, saves, and CR), `creature_type`, `size`, `cr`, `xp`, `ability_scores` (`str dex con int wis cha`, 1..30), `senses`, `languages`, `immunities` (`damage[]`, `conditions[]`), `resistances[]`, `vulnerabilities[]`, `appearance`, optional `visual`, `traits[]`, `actions[]`, optional `bonus_actions[]`, optional `speed_note`.
- Every action has `name`, `kind` (`attack`, `save`, `utility`), `text`, and depending on kind: `attack_bonus` + `reach_ft`/`range_ft`; or `save: {ability, dc}`; plus optional `damage[]` of `{dice, type}`, `conditions[]`, `recharge` (`"5-6"` style), `range_ft`, `emanation_ft`, `targets`.
- Damage types, conditions, and save abilities must be SRD names. Between them the original stat blocks must provide Called Name, Shatter Note, and Broken Promise.

### `loot_tables[]`

`id`, `name`, `gold: {dice}` (`3d6` or `0`), `entries[]` of `{srd_item, qty, chance, optional variant}`. `srd_item` must be on the SRD item allow-list; `variant` names the specific form of a generic entry such as `Weapon, +1` or `Spell Scroll`.

### `encounters[]`

| Field | Type | Rule |
|---|---|---|
| `id`, `name`, `setup`, `notes` | string | |
| `module_id`, `zone_id`, `spawn_point` | string | Zone is the module's zone; spawn point exists in it |
| `party_level` | object | `1 <= min <= max <= 5`, inside the module's range |
| `flags` | object | Exactly `negotiable`, `stealth`, `combat`, `ambush`, `boss` booleans. A true flag requires the matching block (`negotiation`, `stealth`, `ambush`, `boss`) and vice versa |
| `terrain_tags[]` | string[] | Non-empty |
| `cover[]` | string[] | `half:source`, `three_quarters:source`, `full:source` |
| `elevation[]` | string[] | `low:area`, `mid:area`, `high:area` |
| `map` | object | `width`, `height` (8..64), `biome_id` (the zone's biome), `seed_offset` int |
| `enemies[]` | object | `stat_block`, `count`, `role`, `placement`, optional `npc_id`, optional `absent_if` condition, optional `non_combatant: true` (excluded from XP) |
| `allies[]` | object | `companion_id` or `npc_id` + `stat_block`; `placement`; `joins_if` condition or null |
| `waves[]` | object | `wave`, `trigger` (`round`, `enemies_below`, `water_level`), `enemies[]`, `text`. Counted in `xp_total` |
| `conditional_waves[]` | object | Optional. `id`, `condition`, `trigger`, `enemies[]`, `xp` (must equal its enemy sum), `on_defeat_flags_set[]`, `text`. Not counted in `xp_total` |
| `hazards[]` | object | `type` + `text`, or a `rising_water` hazard (below) |
| `interactables[]` | object | Optional. `id`, `at`, `action: "Utilize"`, `turns_required`, optional `requires_item_id`, `requires_flag`, `flags_set[]`, `ends_encounter`, `text` |
| `negotiation` | object or null | `npc_id`, `opening`, `checks[]` of `{skill, ability, dc, modifiers[]}` where each modifier is `{condition, dc_delta, note}`; `success: {text, flags_set[], standing[], xp_awarded}`; `failure: {text, starts_combat: true}` |
| `stealth` | object or null | `group_check: {skill, ability, dc}`, `route`, `success: {text, flags_set[], xp_awarded}`, `failure: {text, starts_combat: true}` |
| `ambush` | object | Required when flagged. `perception_dc`, `surprised_text` |
| `boss` | object | Required when flagged. `phases[]` of `{at_hp_fraction, text}` descending |
| `weir_protection` | object | Optional. `structure_id` (declared in the zone), `breach_flag`, `protected_flag` (nullable), `text` |
| `xp_total` | int | Sum of `count × xp` over `enemies` and `waves`, excluding non-combatants |
| `difficulty` | string | `low`, `moderate`, or `high`, derived from `xp_total` at `party_level.min` against the party-of-four budget |
| `rewards` | object | `gold`, `loot_table_id`, `items[]` (key items), `flags_set[]`, `standing[]` of `{faction_id, delta}` |

**Rising-water hazard.** `type: "rising_water"`, `start_level`, `rise_every_rounds`, optional `rise_every_rounds_if_weir_damaged` with `weir_damaged_flag`, optional `slow_if_flag` with `slow_rise_every_rounds`, optional `skip_if_flag`, `levels[]` of `{level, text}` numbered 0..N, `stop_condition` (condition, may be `interactable_used` with `interactable_id` and `turns`), nullable `stop_flag`. When both the damaged and the slow flag are set the slower rate wins.

## `companion_stories.json` (`file_type: companion_stories`)

Exactly four companions: Willem (Human Fighter), Peg (Halfling Rogue), Berta (Dwarf Cleric), Cedric (Elf Wizard).

| Field | Type | Rule |
|---|---|---|
| `id`, `name`, `full_name`, `voice`, `wants`, `fears` | string | |
| `species`, `class`, `subclass`, `background` | string | SRD 5.2.1 names; the subclass must be the SRD subclass for the class; `subclass_level` is 3 |
| `starting_level` | int | |
| `npc_id` | string | An NPC in `recruit_zone_id` whose `companion_id` points back |
| `recruit_zone_id`, `recruit_spawn_point`, `recruit_flag` | string | |
| `portrait_asset_id` | string | Manifested asset key |
| `build` | object | `ability_scores`, `skills[]`, optional `expertise[]`, `fighting_style`, `equipment[]` (SRD items), `spells[]` (SRD spells; required for Cleric and Wizard) |
| `recruitment_hook` | object | `text`, `conditions[]`, `refusal_text` |
| `personal_quest` | object | `id`, `title`, `summary`, `stages[]` (3+) of `{id, title, zone_id, objective, completion, beat_ids[]}`, `resolutions[]` of `{id, condition, text, approval_delta}` |
| `dialogue_beats[]` | object | 4+. `id`, `where: {zone_id, spawn_point}`, `trigger` (condition), `lines[]` of `{speaker, text, optional choice_id (player only), optional requires_choice_id, optional effects[]}` |
| `faction_reactions` | object | One per faction: `{stance, line, approval_events[] of {event: {type: flag_set, flag}, delta}}` |
| `approval` | object | `start`, `leave_threshold`, nullable `leave_flag` |
| `banter[]` | object | 1+. `with` (another companion), `where: {zone_id}`, `lines[]` |

A `speaker` is a companion id, an NPC id, or `player`.

## `zones/*.json` (`file_type: zone`)

One file per hub. The file name equals the `id`.

| Field | Type | Rule |
|---|---|---|
| `id`, `name` | string | |
| `module_id` | string | The module whose `zone_id` is this zone |
| `biome_id` | string | A biome; equals the module's biome |
| `themes[]` | string[] | `mind_demon` puts the whole file under the mind-demon vocabulary scan |
| `grid` | object | `width`, `height` (16..128), `tile_ft: 5` |
| `seed_override` | int or null | Overrides the biome's default seed for this zone |
| `ambience` | object | `audio_asset_id`, `vfx_asset_ids[]`, `light` |
| `connected_zones[]` | string[] | Reciprocal: if A lists B, B lists A |
| `spawn_points[]` | object | `id`, `x`, `y` (inside the grid), `kind` (`party_entry`, `encounter`, `rest`, `point_of_interest`, `portal`). At least one `portal` and one `encounter` |
| `structures[]` | object | `id`, `name`, `at`, `ac`, `hp`, `count`, `breach_rule`. Referenced by `weir_protection` |
| `props[]` | object | Hand-placed set pieces: `asset_id` (manifested), `x`, `y`, `label` |
| `npcs[]` | object | `id`, `name`, `role`, nullable `faction_id`, nullable `companion_id`, nullable `stat_block`, `at`, nullable `portrait_asset_id`, `dialogue_beats[]` of `{id, condition (nullable), text}`. Every NPC needs at least one `talk` trigger |
| `visiting_npcs[]` | object | Optional. NPCs from other zones who appear here: `npc_id`, `at`, `condition`, `note` |
| `triggers[]` | object | See the Trigger Contract |

Every encounter whose `zone_id` is this zone must be started by exactly the kind of trigger its flags require: an `ambush` trigger if flagged `ambush`, otherwise an `encounter` trigger, placed at the encounter's `spawn_point`.

## `biomes/*.json` (`file_type: biome`)

Exactly five: `river_gorge`, `cliff_town`, `moss_grove`, `limestone_quarry`, `brass_vault`. The file name equals the `id`.

| Field | Type | Rule |
|---|---|---|
| `id`, `name`, `description` | string | |
| `themes[]` | string[] | |
| `palette` | object | Exactly `primary`, `secondary`, `accent`, `water`, `shadow`, `highlight`, each `#rrggbb` |
| `terrain.tiles` | object | terrain key → manifested tile asset key |
| `terrain.weights` | object | Same keys as `tiles`; values sum to 1.000 ± 0.001 |
| `terrain.difficult_terrain[]`, `terrain.impassable[]` | string[] | Terrain keys |
| `props.density_per_100_tiles` | number | |
| `props.min_spacing_tiles` | int | |
| `props.set[]` | object | `asset_id` (manifested), `weight` (sum 1.000), `cover` (`none`, `half`, `three_quarters`, `full`), `on_terrain[]` |
| `cover_rules` | object | Exactly `half`, `three_quarters`, `full`, each a list of terrain keys, prop asset keys, or named map features |
| `elevation_rules` | object | `levels` (1..8), `step_ft` (5 or 10), `max_slope_per_tile`, `cliff_edges`, `high_ground_bias` (0..1), `high_ground_terrain[]`, `low_ground_terrain[]` |
| `water_rules` | object | `shallow_is_difficult_terrain`, `deep_requires_swim`, `current_direction` (`none`/`north`/`south`/`east`/`west`), `current_push_ft` (multiple of 5), `flood_capable`, `flood_fills_terrain[]`, optional `rising_water_levels` |
| `road_rules` | object | `enabled`, `width_tiles`, `terrain` (a terrain key), `connects_spawn_points`, `curviness` (0..1), `avoid_terrain[]` |
| `seed` | object | See the Deterministic Seed Contract |

## `asset_licenses.json` (`file_type: asset_licenses`)

See [`ASSETS.md`](./ASSETS.md) for the policy. Fields: `policy` (`summary`, `binary_rule`, `reference_rule`, `approval_states[]`), `core_pack_references[]` (`key` starting `core.`, `kind`, `usage`), `original_assets[]` (`id`, `kind`, `origin: "original"`, `license: MIT|CC-BY-4.0`, `approval: "ONEOFF APPROVED"`, `file`), `optional_new_art_candidates[]` (`id`, `kind`, `description`, `approval`, `fallback_key` (a core key), `file` (null unless approved), `priority`), `binary_files_in_repo[]`.

## Trigger Contract

A trigger is a point of interaction in a zone. The engine evaluates `conditions` when the party reaches `at`; if all hold, it performs the type-specific behaviour described by `payload`, then applies `effects`. `once: true` triggers are consumed after firing.

```json
{
  "id": "trg_example",
  "type": "talk",
  "at": "sp_some_spawn_point",
  "once": false,
  "conditions": [ { "type": "flag_set", "flag": "some_flag" } ],
  "payload": { "npc_id": "npc_someone" },
  "effects": [ { "type": "set_flag", "flag": "another_flag" } ]
}
```

### Trigger types and payloads

| Type | Payload | Behaviour |
|---|---|---|
| `talk` | `npc_id` (an NPC in this zone) | Opens the NPC's dialogue beats whose conditions hold |
| `chest` | `loot_table_id`, `locked`, `key_item_id` (nullable), `lock_dc` (nullable) | A locked chest needs a key item or a Dexterity (Thieves' Tools) DC |
| `door` | `target_spawn_point` (in this zone), `locked`, `key_item_id`, `lock_dc`, optional `sealed` + `sealed_text` | Moves the party within the zone. A sealed door never opens and exists to deliver its text |
| `loot` | `loot_table_id` | Unlocked pickup |
| `portal` | `target_zone_id` (in `connected_zones`), `target_spawn_point` (in that zone) | Travel between zones |
| `ambush` | `encounter_id`, `perception_dc` | Starts an encounter flagged `ambush`; the party is Surprised unless a Wisdom (Perception) check meets the DC, which must match the encounter's `ambush.perception_dc` |
| `encounter` | `encounter_id` | Starts a visible encounter at this spawn point |
| `weir_protection` | `encounter_id`, `structure_id`, `breach_flag`, `protected_flag` (nullable) | Attaches a structure to an encounter. During that encounter the structure can take damage; at 0 HP `breach_flag` is set, otherwise `protected_flag` is set when the encounter ends. Values must match the encounter's own `weir_protection` block |

### Conditions

| `type` | Fields |
|---|---|
| `flag_set`, `flag_unset` | `flag` (declared in `story_flags`) |
| `standing_at_least`, `standing_at_most` | `faction_id`, `value` (-100..100) |
| `companion_in_party` | `companion_id` |
| `encounter_cleared` | `encounter_id` |
| `quest_stage` | `quest_id`, `stage_id` |
| `item_held` | `item_id` (declared in `key_items`) |
| `skill_check` | `ability`, `skill`, `dc` (5..30) |
| `interactable_used` | `interactable_id`, optional `turns` |
| `all`, `any` | A list of conditions under the key `all` or `any` |

### Effects

| `type` | Fields |
|---|---|
| `set_flag`, `clear_flag` | `flag` |
| `adjust_standing` | `faction_id`, `delta` |
| `start_encounter` | `encounter_id` |
| `start_dialogue` | `npc_id` |
| `grant_item` | `item_id` |
| `grant_loot` | `loot_table_id` |
| `travel` | `zone_id`, `spawn_point` |
| `recruit_companion` | `companion_id` |
| `advance_quest` | `quest_id`, `stage_id` |
| `unlock_module` | `module_id` |

The same condition and effect objects are used in `campaign.json`, `modules.json`, `encounters.json`, and `companion_stories.json` dialogue lines.

## Deterministic Seed Contract

Procedural layout must be reproducible: the same inputs always produce the same map.

1. Each biome declares `seed.default` (an integer in `[0, 2^32)`), `seed.hash: "fnv1a32"`, `seed.rng: "pcg32"`, `seed.chunk_size_tiles: 16`, and a `derivation` string that documents the formula.
2. The effective zone seed is `zone.seed_override` if it is not null, otherwise `biome.seed.default`.
3. For every 16×16 chunk of a zone the generator derives a chunk seed with 32-bit FNV-1a over the UTF-8 string `biome_id + ":" + zone_id + ":" + str(seed) + ":" + str(chunk_x) + ":" + str(chunk_y)`.
4. The chunk seed initialises a PCG32 stream from which every random draw for that chunk is taken, in a fixed order: terrain tiles, elevation, water, roads, props. Draws for one chunk never consume values from another chunk's stream.
5. An encounter's tactical map uses the zone's effective seed plus the encounter's `map.seed_offset`, and the same derivation with the encounter id in place of the zone id.
6. Changing any weight, density, or rule in a biome changes the output; changing only prose fields (`name`, `description`) does not.

## Asset-ID Referencing

Assets are named by dotted keys. `core.*` keys belong to the core WorldAI Battler packs and are resolved by the game. `ironford.*` keys are this mod's own proposed assets and are not resolvable until approved. The fields that carry asset keys are `asset_id`, `fallback_asset_id`, `portrait_asset_id`, `audio_asset_id`, and the `vfx_asset_ids` list. Every key used must be listed in `asset_licenses.json`; a candidate key may only appear as an `asset_id` beside a `fallback_asset_id` that is a core key.

## Validation and Hygiene Gates

`scripts/validate_mod.py` runs these groups and exits non-zero on any error: `parse`, `manifest`, `file_headers`, `unique_ids`, `campaign`, `factions`, `modules`, `encounters`, `companions`, `zones`, `biomes`, `flags_and_items`, `assets`, `hygiene`, `docs`.

The hygiene gate scans every content file (all JSON plus `README.md`, `API.md`, `ASSETS.md`, `PLAN.md`) for third-party setting and product names, and for unfinished-work markers (developer task tags, stand-in words, unwritten-section phrases). It also scans every object marked with the `mind_demon` theme, and every encounter that fields an original stat block, for organic-appendage, parasite, and ship vocabulary. The term lists live at the top of the validator.

`tests/test_mod.py` runs every group against the repository and then proves each gate fires by mutating a temporary copy of the mod.
