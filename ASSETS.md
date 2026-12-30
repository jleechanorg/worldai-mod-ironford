# Assets — Reuse First, Zero Binaries

This mod is **data-only**. The repository contains no art, audio, model, or font binaries. Every visual and audible element is referenced by key into the **core WorldAI Battler asset packs**, which ship with the game and are not redistributed here. The manifest of every key used, and of every proposed new asset, is [`asset_licenses.json`](./asset_licenses.json).

## Rules

1. **Reference, do not copy.** Zones, biomes, encounters, and companions name assets by key (`core.props.driftwood_pile`, `core.audio.vault_hum`). The game resolves the key at load time.
2. **Zero third-party binaries.** No copied art or audio from any source is committed. The validator walks the repository and fails on any file with a binary extension, or any file containing binary data, that is not listed under `original_assets` or `binary_files_in_repo`.
3. **New art is a proposal, not a file.** Original art that the mod would benefit from is listed under `optional_new_art_candidates` with `approval: "awaiting ONEOFF APPROVED"`, `file: null`, and a `fallback_key` that is an existing core pack key. The mod must look and sound complete using only fallbacks.
4. **Approval gate.** A candidate may be committed only after its approval is changed to `ONEOFF APPROVED` by the repository owner. At that point it moves to `original_assets` with `origin: "original"`, a license of `MIT` or `CC-BY-4.0`, and a real `file` path. The validator refuses a candidate with a file path in any other state.
5. **Every reference resolves.** Any `asset_id`, `fallback_asset_id`, `portrait_asset_id`, `audio_asset_id`, or entry in `vfx_asset_ids` anywhere in the mod must appear in the manifest. Candidate keys may only be used as an `asset_id` beside a `fallback_asset_id` that is a core key.

## Manifest Sections

| Section | Contents |
|---|---|
| `policy` | The rules above, and the allowed `approval_states` |
| `core_pack_references` | Every core pack key used, with `kind` (tile, prop, vfx, audio, portrait, miniature) and a short `usage` note |
| `original_assets` | Original binaries committed to the repository. Empty at present. Each entry needs `id`, `kind`, `origin: "original"`, `license`, `approval: "ONEOFF APPROVED"`, `file` |
| `optional_new_art_candidates` | Proposed art, with `id`, `kind`, `description`, `approval`, `fallback_key`, `file: null`, `priority` |
| `binary_files_in_repo` | Any other binary file that must exist in the repository (none at present) |

## Current New-Art Candidates (all awaiting ONEOFF APPROVED)

| Priority | Id | Kind | Description | Fallback |
|---|---|---|---|---|
| 1 | `ironford.art.hollow_cantor_mask_crown` | miniature | The Hollow Cantor: tall angular fiend, cracked porcelain-and-brass mask with no mouth-slit, hollow tuning-fork crown, ringing bronze ribcage of smooth rigid plates, gauntlet-jointed hands | `core.vfx.brass_resonance` |
| 2 | `ironford.art.hollow_chorister_mask` | miniature | Hollow Chorister: smaller mask and crown in the Cantor's image, bronze ribcage, smooth rigid plates | `core.minis.animated_armor_brass_tint` |
| 3 | `ironford.art.brass_tollkeeper_bell_shoulders` | miniature | Brass Tollkeeper: squat fiend in dull brass with bell-shaped shoulders and a featureless mask | `core.minis.gargoyle_brass_tint` |
| 4 | `ironford.art.willow_hen_wreck` | prop | Hero prop for the Willow Hen ferry wreck | `core.props.rowboat_wreck` |
| 5 | `ironford.audio.choir_hum_loop` | audio | Layered bell-and-choir hum built from tuning forks and struck bronze | `core.audio.vault_hum` |

The mind demon designs are deliberately constrained: porcelain, brass, bronze, smooth rigid plates, no soft anatomy, nothing that reads as a parasite or a vehicle. Any concept art submitted for these candidates must follow the same constraint; the validator applies the same vocabulary scan to the candidate descriptions as to the stat blocks.

## Licensing of Referenced Assets

Core WorldAI Battler pack assets remain under the game's own license and are never redistributed here. Mod data (this repository) is MIT. SRD 5.2.1 mechanics are CC-BY-4.0 with attribution in [`LICENSE`](./LICENSE).
