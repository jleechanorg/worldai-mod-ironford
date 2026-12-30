# Plan — *Alder Weir* (Original SRD 5.2.1 Act-1-Scale Mod)

**Goal:** Deliver a rich, reactive, Act-1-scale tactical campaign (levels 1–5, ~16 encounters, multiple infiltration paths, companion arcs, and branching endings) using **100% original** names, story, maps, and art on top of **SRD 5.2.1 (CC-BY-4.0)**.

## Premise

During the spring thaw, a river ferry wrecks below the cliffside mill town of **Alder**. Survivors crawl ashore to find a buried brass flood-gate beneath the gorge vibrating with a low bell-like hum — drawing iron nails, coins, and blades down the slope, and filling sleepers along the river with waking dreams of drowned voices. Three factions race to claim the grove, the quarry, and the sluice before the meltwater snaps the upper dam.

## Core Zones (5 Original Hubs)

1. **Driftbank (Levels 1–2):** Wrecked ferry landing, tangled willow banks, driftwood camp. Teaches tactical positioning, cover, elevation, and resting; introduces the first companion.
2. **Alder Market & Mill (Levels 2–3):** Cliffside town hub featuring *Hilda's Tap* tavern, the smithy, the dam-keeper's hall, a riverside shrine, and notice-board contracts.
3. **Reedbank (Levels 2–3):** A threatened riverside druid grove whose ancient root-system braces the upper weir. The Bank of Ost wants to cut and bore straight through Reedbank; druids fight to keep the dam alive while goblin scouts probe the banks.
4. **The Timber Yard (Levels 3–4):** Limestone pit and timber palisade held by the Barge Men and allied **goblin war-bands** (SRD 5.2.1). Supports **three distinct approaches**: negotiate a truce/trade, sneak through the drainage culvert, or assault the terrace wall.
5. **The Drain Works (Levels 4–5):** Subterranean brass sluice chambers, counterweight shafts, and rising-water arenas housing **mind demons** led by **The Choirman**.
   - **Original Look:** tall, angular fiends wearing cracked porcelain-and-brass masks, hollow tuning-fork crowns, and ringing bronze ribcages (smooth rigid plates, zero organic appendages, zero ships).
   - **Original Lore:** entities sealed beneath the old weir that feed on remembered voices and broken oaths drifting downriver, whispering through bronze pipes to lure sleepers to open the sluice.
   - **SRD 5.2.1 Abilities:** *Called Name* (psychic save / lure), *Shatter Note* (AoE thunder-psychic wave), *Broken Promise* (imposes disadvantage on a foe repeating its last target).

## Factions (3-Way Conflict)

- **The Town Militia & Reedbank Wardens:** Alder townsfolk, dam keepers, and druids protecting the weir and the grove's living roots.
- **The Barge Men & Goblin War-Bands:** Hungry river raiders and SRD 5.2.1 goblin companies driven out of the flooded lowlands who seized the quarry for shelter and grain.
- **The Bank of Ost:** Visiting engineers and financiers willing to clear the grove and unseal the humming vault for salvage — whatever happens to the town downstream.

## Original Recruitable Companions (SRD 5.2.1 Classes)

| Name | Species & Class | Hook & Personal Arc |
|---|---|---|
| **Willem** | Human Fighter | River-guard sergeant hunting the missing ferry escort inside the Timber Yard. |
| **Peg** | Halfling Rogue | Ferry purser carrying a water-stained ledger that ties the Bank of Ost to the sabotage. |
| **Berta** | Dwarf Cleric | Mason-priestess trying to brace the cracked lower sluice before the thaw peaks. |
| **Cedric** | Elf Wizard | Former water-surveyor who sketched the brass gate years ago and hid the key-chart. |

## Encounter Outline (~16 Tactical Fights)

- **Driftbank (3):** Ferry wreck scavengers · Flooded ford goblin scouts · Sluice-drain cave ambush
- **Alder & Roads (3):** Mill-bridge extortion · Timber-road wolves · Shoring-yard saboteurs
- **Reedbank Druid Grove (3):** Bank timber-crew standoff · Root-bank goblin skirmish · Shrine crypt skeletons
- **Timber Yard (4):** Outer gate goblin patrol (negotiable) · Culvert guards (stealth bypass) · Terrace archers · War-band captain boss room
- **Drain Works (3):** Counterweight hall (mind demon choir) · Rising-water sluice puzzle fight · **The Choirman** (arch mind demon) & faction showdown finale

## Act 1 Endings (3+ Outcomes)

1. **Hold the Weir (Watch):** Seal the vault, reinforce the upper dam, open the valley road.
2. **Share the Quarry (Truce):** Broker a winter charter between the Militia and the Barge Men; expose the Bank ledger.
3. **Break the Seal (Bank / Raider):** Open the vault for salvage or plunder, flooding the lower bend and setting up an Act 2 departure.

## Production Milestones

1. **M1 — Manifest & Schema (`v0.1.0`, done):** `mod.json`, `README.md`, `PLAN.md`, `LICENSE`.
2. **M2 — Vertical Slice (`v0.2.0`, data authored):** Driftbank (`campaign.json`, `modules.json`, `encounters.json`, 3 playable SRD 5.2.1 encounters, Willem + Peg recruitment).
3. **M3 — Town & Factions (`v0.3.0`, data authored):** Alder hub, notice-board side contracts, Town Militia vs Bank of Ost ledger branch.
4. **M4 — Timber Yard (`v0.4.0`, data authored):** All 3 infiltration routes (talk / sneak / assault) + Berta & Cedric arcs.
5. **M5 — Vault Finale (`v1.0.0`, data authored; in-client playtest pending):** 3 Drain Works encounters, rising-water arena triggers, all 3 endings + end-to-end automated playtest verification.

## Asset & Naming Rules

- Use **original** modular map specs and character recipes only — zero imported third-party art, audio, or layouts.
- Mechanics strictly follow **SRD 5.2.1 (CC-BY-4.0)** — no proprietary spells, subclasses, monsters, or lore.
- Any pull request introducing third-party IP text, names, or assets will be declined.
