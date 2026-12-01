"""Tiếng người đúng giới, ghế không bị thiếu, người bệnh nằm giường, đạo cụ mới (máy tính, mâm cơm, giường, chó,
mèo, ba lô, ghế đỏ) và ảnh chèn bát cơm / mâm cơm nhìn từ trên xuống."""
import unittest
from pathlib import Path
from types import SimpleNamespace

import skia

from storytoon.audio import library
from storytoon.paths import INSERTS
from storytoon.render import furniture, lie_spots, seats
from storytoon.render.compositor import _seat_for
from storytoon.render.location import Slot
from storytoon.schema import CharacterDef, CharacterInShot, Line, Shot, Storyboard


def _sb(shots, chars):
    return Storyboard(title="t", locations=[], shots=shots, characters=chars)


class VocalGenderTest(unittest.TestCase):
    def test_male_cry_dropped_for_women(self):
        chars = [CharacterDef(id="lan", name="Lan", gender="female"), CharacterDef(id="nam", name="Nam", gender="male")]
        shots = [Shot(id="s1", location="x", sfx=["death_cry", "door_knock"],
                      characters=[CharacterInShot(id="lan")], lines=[Line(text="Tiếng hét thất thanh.")]),
                 Shot(id="s2", location="x", sfx=["death_cry"], characters=[CharacterInShot(id="nam")]),
                 Shot(id="s3", location="x", sfx=["crying"], characters=[CharacterInShot(id="nam")])]
        sb = _sb(shots, chars)
        removed = library.fix_vocal_sfx(sb)
        self.assertEqual(sb.shots[0].sfx, ["door_knock"])
        self.assertEqual(sb.shots[1].sfx, ["death_cry"])
        self.assertEqual(sb.shots[2].sfx, [])
        self.assertEqual(len(removed), 2)
        self.assertIn("GIỌNG NAM", library.sfx_guide()["death_cry"])


class SeatTest(unittest.TestCase):
    sit = SimpleNamespace(action=SimpleNamespace(sit=True))

    def test_none_without_baked_seat_gets_chair(self):
        cis = CharacterInShot(id="a", slot="left", action="sit", seat="none")
        self.assertEqual(_seat_for(cis, self.sit, Slot(100, 900, 1.0)), seats.DEFAULT_SEAT)

    def test_none_on_baked_seat_stays_empty(self):
        cis = CharacterInShot(id="a", slot="sofa", action="sit", seat="none")
        self.assertIsNone(_seat_for(cis, self.sit, Slot(100, 900, 1.0), slot_exists=True))
        cis2 = CharacterInShot(id="a", slot="left", action="sit")
        self.assertIsNone(_seat_for(cis2, self.sit, Slot(100, 900, 1.0, None, "sit")))

    def test_missing_sofa_slot_gets_chair(self):
        cis = CharacterInShot(id="a", slot="sofa", action="sit")
        self.assertEqual(_seat_for(cis, self.sit, Slot(100, 900, 1.0), slot_exists=False), seats.DEFAULT_SEAT)
        self.assertEqual(seats.resolve("red_chair"), "plastic_chair_red")


class SickBedTest(unittest.TestCase):
    def test_illness_means_bed(self):
        self.assertTrue(lie_spots.wants_bed("dead", "Bà qua đời sau nhiều tháng bị bệnh."))
        self.assertFalse(lie_spots.wants_bed("dead", "Anh ta gục xuống sàn nhà."))
        self.assertEqual(lie_spots.bed_kind("Anh ấy mất trong bệnh viện.", "nha"), "hospital_bed")
        self.assertEqual(lie_spots.bed_kind("Bà ốm nặng.", "hanh_lang_tang4_benh_vien"), "hospital_bed")
        self.assertEqual(lie_spots.bed_kind("Bà ốm nặng.", "hien_nha_long_chim"), "bed")


class NewPropsTest(unittest.TestCase):
    def test_props_draw(self):
        s = skia.Surface(600, 600)
        for k in ("desktop_computer", "meal_tray", "bed", "hospital_bed", "dog", "cat", "school_backpack",
                  "red_plastic_chair", "backpack"):
            self.assertIn(k, furniture.ITEMS)
            furniture.draw_prop(s.getCanvas(), k, 300, 560, 0.4)
        furniture.draw_bed(s.getCanvas(), "hospital_bed", 300, 560, 0.4, 500, 1)
        furniture.draw_blanket(s.getCanvas(), "bed", 300, 560, 0.4, 500, -1, 80)
        for k in ("bed", "dog", "cat", "red_plastic_chair"):
            self.assertIn(k, furniture.FLOOR_ITEMS)
        self.assertIn("meal_tray", furniture.TABLE_ITEMS)
        self.assertEqual(furniture.resolve("ghe_do"), "red_plastic_chair")

    def test_top_down_inserts_exist(self):
        for iid in ("rice_bowl_top", "meal_tray_top"):
            self.assertTrue((Path(INSERTS) / f"{iid}.png").exists(), iid)
            self.assertTrue((Path(INSERTS) / f"{iid}.json").exists(), iid)


if __name__ == "__main__":
    unittest.main()
