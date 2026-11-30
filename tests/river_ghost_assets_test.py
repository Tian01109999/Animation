"""Lô 10: bối cảnh sông nước / nghĩa địa / bến sông / thuyền, hồn ma trẻ em, đèn pin + đèn dầu."""
import json
import unittest
from pathlib import Path

import skia

from storytoon import asset_library
from storytoon.paths import ACTIONS, LOCATIONS
from storytoon.render import furniture, handheld
from storytoon.schema import CharacterInShot, Line, Shot, Storyboard
from storytoon.script import vocab
from storytoon.script.postprocess import finalize

NEW_LOCS = ("song_nuoc_que", "nghia_dia_lang", "ben_song_lang", "thuyen_tren_song")
NEW_CHARS = ("be_trai_ma_chet_duoi", "be_gai_ma_ao_trang")


class RiverGhostAssetsTest(unittest.TestCase):
    def test_locations_in_library_with_four_variants(self):
        data = asset_library.catalog()
        for lid in NEW_LOCS:
            got = [e for e in data["locations"] if e["id"] == lid or e["id"].startswith(lid + "__")]
            self.assertEqual(len(got), 4, lid)
            self.assertTrue(all(e["ready"] and e.get("style") == "cutout" for e in got), lid)

    def test_boat_slots_clip_at_gunwale(self):
        slots = json.loads((Path(LOCATIONS) / "thuyen_tren_song" / "location.json").read_text(encoding="utf-8"))["slots"]
        for name in ("left", "center", "right", "boat_sit"):
            s = slots[name]
            self.assertLess(s["clip_bottom"], s["y"], name)      # mạn thuyền che phần chân
        self.assertEqual(slots["boat_sit"]["pose"], "sit")

    def test_ghost_children(self):
        data = {e["id"]: e for e in asset_library.catalog()["characters"]}
        for cid in NEW_CHARS:
            e = data[cid]
            self.assertTrue(e["ready"])
            self.assertEqual(e["age"], "child")
            self.assertIn("ghost", e.get("traits", []) + e.get("tags", []))

    def test_held_lights(self):
        self.assertEqual(handheld.resolve("Torch"), "flashlight")
        self.assertEqual(handheld.resolve("đèn dầu".replace("đ", "d").replace("è", "e").replace("ầ", "a")), "oil_lamp")
        for act in ("hold_flashlight", "hold_lamp"):
            self.assertIn(act, vocab.ACTIONS)
            self.assertTrue((Path(ACTIONS) / f"{act}.json").exists())
        s = skia.Surface(300, 300)
        for k in ("oil_lamp", "oil_lamp_unlit", "flashlight"):
            furniture.draw_prop(s.getCanvas(), k, 150, 280, 0.8)

    def test_held_prop_not_blocking_and_not_cutaway(self):
        shot = Shot(id="s1", location="nghia_dia_lang", lines=[Line(text="Anh soi đèn pin.")],
                    characters=[CharacterInShot(id="a", action="walk", prop="Torch")])
        sb = finalize(Storyboard(title="t", characters=[], locations=[], shots=[shot]))
        self.assertEqual(sb.shots[0].characters[0].prop, "flashlight")
        self.assertTrue(asset_library._held("flashlight"))
        self.assertFalse(asset_library._held("phone"))     # điện thoại giữ cách cũ (ảnh chèn)


if __name__ == "__main__":
    unittest.main()
