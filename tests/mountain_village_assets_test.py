"""Lô 11 (truyện làng miền núi): 13 bối cảnh + biến thể, 8 ảnh chèn, đạo cụ mới và đồ cầm tay (gậy, dao, thuốc lá)."""
import json
import unittest
from pathlib import Path

import skia

from storytoon import asset_library
from storytoon.paths import INSERTS, LOCATIONS
from storytoon.render import furniture, handheld
from storytoon.render.compositor import ShotRenderer
from storytoon.schema import CharacterDef, CharacterInShot, LocationDef, Shot, ShotProp, Storyboard

LOCS = ("lang_mien_nui", "duong_nui_vao_lang", "nha_go_mien_nui", "nha_go_mien_nui_trong", "nha_truong_thon",
        "nha_ong_ba", "mieu_than_nui", "mieu_than_nui_trong", "cong_lang_cay_da", "bai_da_rung", "phong_nha_nghi",
        "nghia_trang_suon_nui", "xe_khach_duong_nui")
INS = ("mountain_god_statue", "incense_bowl_close", "white_incense_pellets", "rope_tied_wrists", "black_cloth_shoes",
       "knife_on_table", "cigarettes_lighter", "wedding_dress")
PROPS = ("incense_bowl", "god_statue", "kitchen_knife", "cigarettes_lighter", "rope_coil", "folded_blanket",
         "cloth_shoes", "motorbike")


class LibraryTest(unittest.TestCase):
    def test_locations_with_variants(self):
        cat = {e["id"]: e for e in json.loads((Path(LOCATIONS).parent / "catalog" / "locations.json")
                                               .read_text(encoding="utf-8"))["locations"]} \
            if (Path(LOCATIONS).parent / "catalog" / "locations.json").exists() else {}
        ready = {e["id"] for e in asset_library.catalog()["locations"] if e.get("ready")}
        for lid in LOCS:
            self.assertIn(lid, ready, lid)
            for tod in (cat.get(lid) or {}).get("time_variants", [])[1:]:
                self.assertIn(f"{lid}__{tod}", ready, f"{lid}__{tod}")

    def test_inserts(self):
        ready = {e["id"] for e in asset_library.catalog()["inserts"]}
        for iid in INS:
            self.assertIn(iid, ready)
            self.assertTrue((Path(INSERTS) / f"{iid}.png").exists(), iid)

    def test_props_and_held(self):
        s = skia.Surface(800, 600)
        for k in PROPS:
            self.assertIn(k, furniture.ITEMS)
            furniture.draw_prop(s.getCanvas(), k, 400, 560, 0.4)
        for k in ("rope_coil", "folded_blanket", "cloth_shoes", "motorbike"):
            self.assertIn(k, furniture.FLOOR_ITEMS)
        self.assertEqual(furniture.resolve("xe_om"), "motorbike")
        self.assertEqual(furniture.resolve("bat_huong"), "incense_bowl")
        for raw, want in (("walking_stick", "cane"), ("gay_chong", "cane"), ("dao", "knife"),
                          ("thuoc_la", "cigarette")):
            self.assertEqual(handheld.resolve(raw), want)
        self.assertTrue(asset_library._held("cane"))


class RenderTest(unittest.TestCase):
    def test_shrine_shot_with_props_and_held(self):
        chars = [CharacterDef(id="ba", name="Ông Ba", gender="male", age="old", asset_id="ong_cu_hoi_dau"),
                 CharacterDef(id="d", name="Dũng", gender="male", age="adult", asset_id="nam_trung_nien_dau_dinh")]
        locs = [LocationDef(id="m", name="miếu thần núi", time_of_day="night", asset_id="mieu_than_nui_trong")]
        shot = Shot(id="s", location="m", framing="wide", camera="static", duration=1,
                    characters=[CharacterInShot(id="ba", slot="left", prop="cane"),
                                CharacterInShot(id="d", slot="right", prop="knife")],
                    props=[ShotProp(kind="rope_coil")])
        sb = Storyboard(title="t", characters=chars, locations=locs, shots=[shot])
        asset_library.validate(sb)
        r = ShotRenderer(shot, sb, None, width=320, height=180)
        self.assertEqual(r.npcs, [])          # miếu: không có người qua đường
        r.frame(2)


if __name__ == "__main__":
    unittest.main()
