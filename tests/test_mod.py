"""Unit tests for the Alder Weir mod pack.

Run with:  python3 -m unittest discover -s tests -v

The first group of tests runs every validator check against the repository
and expects zero errors. The second group copies the mod into a temporary
directory, breaks one thing at a time, and asserts that the relevant check
reports it. Standard library only.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VALIDATOR_PATH = os.path.join(ROOT, "scripts", "validate_mod.py")

spec = importlib.util.spec_from_file_location("validate_mod", VALIDATOR_PATH)
vm = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(vm)


def load(root: str, rel: str):
    with open(os.path.join(root, rel), "r", encoding="utf-8") as fh:
        return json.load(fh)


def save(root: str, rel: str, data) -> None:
    with open(os.path.join(root, rel), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


class RepositoryPasses(unittest.TestCase):
    """Every check passes on the committed mod."""

    @classmethod
    def setUpClass(cls):
        cls.results = vm.run_all(ROOT)
        cls.mod = vm.Mod(ROOT)
        cls.idx = vm.Index(cls.mod)

    def test_no_parse_errors(self):
        self.assertEqual(self.results.get("parse", []), [])

    def test_every_check_group_ran(self):
        self.assertEqual(set(self.results.keys()), {name for name, _ in vm.CHECKS})

    def _assert_clean(self, name: str):
        errs = self.results.get(name)
        self.assertIsNotNone(errs, f"check {name} did not run")
        self.assertEqual(errs, [], "\n".join(errs or []))

    def test_manifest(self):
        self._assert_clean("manifest")

    def test_file_headers(self):
        self._assert_clean("file_headers")

    def test_unique_ids(self):
        self._assert_clean("unique_ids")

    def test_campaign(self):
        self._assert_clean("campaign")

    def test_factions(self):
        self._assert_clean("factions")

    def test_modules(self):
        self._assert_clean("modules")

    def test_encounters(self):
        self._assert_clean("encounters")

    def test_companions(self):
        self._assert_clean("companions")

    def test_zones(self):
        self._assert_clean("zones")

    def test_biomes(self):
        self._assert_clean("biomes")

    def test_flags_and_items(self):
        self._assert_clean("flags_and_items")

    def test_assets(self):
        self._assert_clean("assets")

    def test_hygiene(self):
        self._assert_clean("hygiene")

    def test_docs(self):
        self._assert_clean("docs")

    def test_total_is_zero(self):
        total = sum(len(v) for v in self.results.values())
        self.assertEqual(total, 0)

    # Content shape required by the plan.
    def test_mod_manifest_values(self):
        m = load(ROOT, "mod.json")
        self.assertEqual(m["schema_version"], 1)
        self.assertIs(m["enabled_by_default"], False)

    def test_plan_scale(self):
        self.assertEqual(len(self.idx.modules), 5)
        self.assertEqual(len(self.idx.encounters), 16)
        self.assertEqual(len(self.idx.companions), 4)
        self.assertEqual(len(self.idx.factions), 3)
        self.assertEqual(len(self.idx.endings), 3)
        self.assertEqual(len(self.idx.zones), 5)
        self.assertEqual(set(self.idx.biomes), {"river_gorge", "cliff_town", "moss_grove", "limestone_quarry", "brass_vault"})

    def test_quarry_has_three_routes(self):
        routes = self.idx.modules["mod_quarry_stockade"]["infiltration_routes"]
        self.assertEqual({r["approach"] for r in routes}, {"talk", "sneak", "fight"})

    def test_levels_one_to_five_are_covered(self):
        levels = set()
        for e in self.idx.encounters.values():
            levels.update(range(e["party_level"]["min"], e["party_level"]["max"] + 1))
        self.assertEqual(levels, {1, 2, 3, 4, 5})

    def test_mind_demons_have_named_abilities(self):
        cantor = self.idx.stat_blocks["the_hollow_cantor"]
        names = {a["name"] for a in cantor["actions"]}
        self.assertTrue({"Called Name", "Shatter Note", "Broken Promise"} <= names)
        for sid in ("hollow_chorister", "brass_tollkeeper", "the_hollow_cantor"):
            self.assertEqual(self.idx.stat_blocks[sid]["theme"], "mind_demon")
            self.assertIn(self.idx.stat_blocks[sid]["srd_chassis"], vm.SRD_MONSTERS)

    def test_rising_water_in_vault(self):
        for eid in ("enc_fv_rising_water_sluice", "enc_fv_hollow_cantor_finale"):
            kinds = {h["type"] for h in self.idx.encounters[eid]["hazards"]}
            self.assertIn("rising_water", kinds)

    def test_every_trigger_type_used(self):
        seen = set()
        for z in self.idx.zones.values():
            seen.update(t["type"] for t in z["triggers"])
        self.assertEqual(seen, vm.TRIGGER_TYPES)

    def test_no_binaries_committed(self):
        assets = load(ROOT, "asset_licenses.json")
        self.assertEqual(assets["original_assets"], [])
        self.assertEqual(assets["binary_files_in_repo"], [])
        for c in assets["optional_new_art_candidates"]:
            self.assertEqual(c["approval"], "awaiting ONEOFF APPROVED")
            self.assertIsNone(c["file"])


class GatesFire(unittest.TestCase):
    """Each gate reports the fault it exists to catch."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ironford-test-")
        self.root = os.path.join(self.tmp, "mod")
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__", "tests"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def errors(self, group: str):
        results = vm.run_all(self.root)
        return results.get(group, []) + results.get("parse", [])

    def assertErrorMentions(self, group: str, needle: str):
        errs = self.errors(group)
        self.assertTrue(any(needle in e for e in errs), f"expected an error mentioning {needle!r} in {group}, got: {errs}")

    def test_unparseable_json_is_reported(self):
        with open(os.path.join(self.root, "factions.json"), "a", encoding="utf-8") as fh:
            fh.write("{ this is not json")
        self.assertErrorMentions("parse", "factions.json")

    def test_enabled_by_default_true_fails(self):
        m = load(self.root, "mod.json")
        m["enabled_by_default"] = True
        save(self.root, "mod.json", m)
        self.assertErrorMentions("manifest", "enabled_by_default")

    def test_schema_version_two_fails(self):
        m = load(self.root, "mod.json")
        m["schema_version"] = 2
        save(self.root, "mod.json", m)
        self.assertErrorMentions("manifest", "schema_version")
        c = load(self.root, "campaign.json")
        c["schema_version"] = 2
        save(self.root, "campaign.json", c)
        self.assertErrorMentions("file_headers", "campaign.json")

    def test_duplicate_id_fails(self):
        enc = load(self.root, "encounters.json")
        enc["encounters"][1]["id"] = enc["encounters"][0]["id"]
        save(self.root, "encounters.json", enc)
        self.assertErrorMentions("unique_ids", "duplicate id")

    def test_unknown_flag_reference_fails(self):
        z = load(self.root, "zones/zone_gravel_bend.json")
        z["triggers"][0]["conditions"].append({"type": "flag_set", "flag": "flag_that_does_not_exist"})
        save(self.root, "zones/zone_gravel_bend.json", z)
        self.assertErrorMentions("zones", "flag_that_does_not_exist")
        self.assertErrorMentions("flags_and_items", "flag_that_does_not_exist")

    def test_unset_declared_flag_fails(self):
        c = load(self.root, "campaign.json")
        c["story_flags"].append({"id": "orphan_flag", "description": "Nothing sets or reads this."})
        save(self.root, "campaign.json", c)
        self.assertErrorMentions("flags_and_items", "orphan_flag")

    def test_zone_biome_module_mismatch_fails(self):
        z = load(self.root, "zones/zone_moss_hollow.json")
        z["biome_id"] = "brass_vault"
        save(self.root, "zones/zone_moss_hollow.json", z)
        self.assertErrorMentions("modules", "biome")

    def test_encounter_in_wrong_module_fails(self):
        enc = load(self.root, "encounters.json")
        enc["encounters"][0]["module_id"] = "mod_flood_gate_vault"
        save(self.root, "encounters.json", enc)
        self.assertErrorMentions("modules", "module_id")

    def test_companion_npc_backlink_fails(self):
        z = load(self.root, "zones/zone_gravel_bend.json")
        for n in z["npcs"]:
            if n["id"] == "npc_bramwell":
                n["companion_id"] = None
        save(self.root, "zones/zone_gravel_bend.json", z)
        self.assertErrorMentions("companions", "npc_bramwell")

    def test_faction_ending_effect_missing_fails(self):
        f = load(self.root, "factions.json")
        del f["factions"][0]["ending_effects"]["ending_hold_the_weir"]
        save(self.root, "factions.json", f)
        self.assertErrorMentions("factions", "ending_effects")

    def test_xp_total_mismatch_fails(self):
        enc = load(self.root, "encounters.json")
        enc["encounters"][0]["xp_total"] += 50
        save(self.root, "encounters.json", enc)
        self.assertErrorMentions("encounters", "xp_total")

    def test_non_srd_monster_fails(self):
        enc = load(self.root, "encounters.json")
        enc["stat_blocks"]["Invented Horror"] = {"kind": "srd", "cr": "1", "xp": 200}
        enc["encounters"][0]["enemies"].append({"stat_block": "Invented Horror", "count": 1, "role": "x", "placement": "y"})
        enc["encounters"][0]["xp_total"] += 200
        save(self.root, "encounters.json", enc)
        self.assertErrorMentions("encounters", "Invented Horror")

    def test_non_srd_damage_type_fails(self):
        enc = load(self.root, "encounters.json")
        enc["stat_blocks"]["the_hollow_cantor"]["actions"][1]["damage"][0]["type"] = "Sonic"
        save(self.root, "encounters.json", enc)
        self.assertErrorMentions("encounters", "Sonic")

    def test_non_srd_spell_fails(self):
        c = load(self.root, "companion_stories.json")
        c["companions"][3]["build"]["spells"].append("Invented Cantrip")
        save(self.root, "companion_stories.json", c)
        self.assertErrorMentions("companions", "Invented Cantrip")

    def test_biome_weights_must_sum_to_one(self):
        b = load(self.root, "biomes/river_gorge.json")
        b["terrain"]["weights"]["gravel"] += 0.2
        save(self.root, "biomes/river_gorge.json", b)
        self.assertErrorMentions("biomes", "sum to")

    def test_seed_contract_enforced(self):
        b = load(self.root, "biomes/brass_vault.json")
        b["seed"]["hash"] = "md5"
        save(self.root, "biomes/brass_vault.json", b)
        self.assertErrorMentions("biomes", "fnv1a32")

    def test_spawn_point_outside_grid_fails(self):
        z = load(self.root, "zones/zone_quarry_stockade.json")
        z["spawn_points"][0]["x"] = 999
        save(self.root, "zones/zone_quarry_stockade.json", z)
        self.assertErrorMentions("zones", "outside grid")

    def test_portal_to_unconnected_zone_fails(self):
        z = load(self.root, "zones/zone_gravel_bend.json")
        for t in z["triggers"]:
            if t["type"] == "portal":
                t["payload"]["target_zone_id"] = "zone_flood_gate_vault"
                t["payload"]["target_spawn_point"] = "sp_dry_gallery"
        save(self.root, "zones/zone_gravel_bend.json", z)
        self.assertErrorMentions("zones", "connected_zones")

    def test_unmanifested_asset_reference_fails(self):
        z = load(self.root, "zones/zone_gravel_bend.json")
        z["props"].append({"asset_id": "core.props.not_in_manifest", "x": 1, "y": 1, "label": "x"})
        save(self.root, "zones/zone_gravel_bend.json", z)
        self.assertErrorMentions("assets", "core.props.not_in_manifest")

    def test_unmanifested_binary_fails(self):
        with open(os.path.join(self.root, "stray.png"), "wb") as fh:
            fh.write(b"\x89PNG\r\n\x1a\n\x00\x00")
        self.assertErrorMentions("assets", "stray.png")

    def test_candidate_with_file_before_approval_fails(self):
        a = load(self.root, "asset_licenses.json")
        a["optional_new_art_candidates"][0]["file"] = "art/cantor.png"
        save(self.root, "asset_licenses.json", a)
        self.assertErrorMentions("assets", "ONEOFF APPROVED")

    def test_third_party_ip_term_fails(self):
        c = load(self.root, "campaign.json")
        c["overview"]["tone"] += " Set on the Sword Coast."
        save(self.root, "campaign.json", c)
        self.assertErrorMentions("hygiene", "third-party IP")

    def test_placeholder_marker_fails(self):
        c = load(self.root, "campaign.json")
        c["overview"]["tone"] += " " + "TO" + "DO: finish this."
        save(self.root, "campaign.json", c)
        self.assertErrorMentions("hygiene", "placeholder marker")

    def test_mind_demon_organic_term_fails(self):
        enc = load(self.root, "encounters.json")
        enc["stat_blocks"]["the_hollow_cantor"]["appearance"] += " It has four tentacles."
        save(self.root, "encounters.json", enc)
        self.assertErrorMentions("hygiene", "tentacles")

    def test_mind_demon_ship_term_fails(self):
        c = load(self.root, "campaign.json")
        for a in c["antagonists"]:
            if a["id"] == "antag_hollow_cantor":
                a["lore"] += " It arrived on a ship."
        save(self.root, "campaign.json", c)
        self.assertErrorMentions("hygiene", "ship")

    def test_mind_demon_parasite_term_fails(self):
        z = load(self.root, "zones/zone_flood_gate_vault.json")
        z["npcs"][1]["dialogue_beats"][0]["text"] += " It needs a host."
        save(self.root, "zones/zone_flood_gate_vault.json", z)
        self.assertErrorMentions("hygiene", "host")

    def test_cantor_ability_set_is_fixed(self):
        c = load(self.root, "campaign.json")
        for a in c["antagonists"]:
            if a["id"] == "antag_hollow_cantor":
                a["abilities"] = ["Called Name"]
        save(self.root, "campaign.json", c)
        self.assertErrorMentions("campaign", "Broken Promise")

    def test_retired_display_name_in_json_fails(self):
        c = load(self.root, "campaign.json")
        c["overview"]["tone"] += " Welcome to " + "Iron" + "ford."
        save(self.root, "campaign.json", c)
        self.assertErrorMentions("hygiene", "retired display name")

    def test_retired_companion_name_in_dialogue_fails(self):
        cs = load(self.root, "companion_stories.json")
        cs["companions"][0]["dialogue_beats"][0]["lines"][0]["text"] += " Call me " + "Bram" + "well."
        save(self.root, "companion_stories.json", cs)
        self.assertErrorMentions("hygiene", "retired display name")

    def test_retired_name_in_doc_prose_fails(self):
        with open(os.path.join(self.root, "README.md"), "a", encoding="utf-8") as fh:
            fh.write("\nThe tavern used to be called the Copper " + "Kettle.\n")
        self.assertErrorMentions("hygiene", "documentation prose")

    def test_retired_name_inside_internal_id_is_allowed(self):
        results = vm.run_all(self.root)
        self.assertEqual(results["hygiene"], [])
        self.assertIn("comp_bramwell", vm.Index(vm.Mod(self.root)).companions)

    def test_new_display_names_present(self):
        m = load(self.root, "mod.json")
        self.assertEqual(m["name"], "Alder Weir")
        self.assertEqual(m["id"], "ironford-srd-act1")
        idx = vm.Index(vm.Mod(self.root))
        self.assertEqual({c["name"] for c in idx.companions.values()}, {"Willem", "Peg", "Berta", "Cedric"})
        self.assertEqual({idx.modules[m]["name"] for m in idx.modules}, {"Driftbank", "Alder Market & Mill", "Reedbank", "The Timber Yard", "The Drain Works"})
        self.assertEqual(idx.stat_blocks["the_hollow_cantor"]["name"], "The Choirman")

    def test_missing_doc_fails(self):
        os.remove(os.path.join(self.root, "API.md"))
        self.assertErrorMentions("docs", "API.md")

    def test_license_without_srd_notice_fails(self):
        with open(os.path.join(self.root, "LICENSE"), "w", encoding="utf-8") as fh:
            fh.write("MIT License only.\n")
        self.assertErrorMentions("docs", "LICENSE")

    def test_main_exit_codes(self):
        quiet = io.StringIO()
        with contextlib.redirect_stdout(quiet):
            self.assertEqual(vm.main(["--root", ROOT]), 0)
        m = load(self.root, "mod.json")
        m["enabled_by_default"] = True
        save(self.root, "mod.json", m)
        with contextlib.redirect_stdout(quiet):
            self.assertEqual(vm.main(["--root", self.root]), 1)
        self.assertIn("VALIDATION PASSED", quiet.getvalue())
        self.assertIn("VALIDATION FAILED", quiet.getvalue())


if __name__ == "__main__":
    unittest.main()
