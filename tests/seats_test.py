"""Seat props under sitting characters (storytoon/render/seats.py + compositor wiring + LLM schema/postprocess)."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

from storytoon.render import seats  # noqa: E402
from storytoon.render.location import Slot  # noqa: E402


class SeatLogicTests(unittest.TestCase):
    def test_resolve(self):
        self.assertEqual(seats.resolve("Wooden chair"), "wooden_chair")
        self.assertEqual(seats.resolve("stool"), "plastic_stool")
        self.assertIsNone(seats.resolve("none"))
        self.assertIsNone(seats.resolve("throne_of_gold"))
        self.assertIsNone(seats.resolve(None))

    def test_auto_rule(self):
        self.assertTrue(seats.wants_auto_seat("left", None))
        self.assertFalse(seats.wants_auto_seat("sofa", None))
        self.assertFalse(seats.wants_auto_seat("center", 1500.0))

    def test_seat_for(self):
        from storytoon.render.compositor import _seat_for

        class A:  # minimal Animator stand-in
            class action:
                sit = True
        from storytoon.schema import CharacterInShot
        free = Slot(100, 1800)
        baked = Slot(100, 1800, pose="sit")
        self.assertEqual(_seat_for(CharacterInShot(id="a", action="sit"), A, free), seats.DEFAULT_SEAT)
        self.assertIsNone(_seat_for(CharacterInShot(id="a", action="sit"), A, baked))
        # "none" chỉ được tôn trọng khi slot có chỗ ngồi vẽ sẵn; chỗ trống -> vẫn vẽ ghế (không ngồi lơ lửng)
        self.assertIsNone(_seat_for(CharacterInShot(id="a", action="sit", seat="none"), A, baked))
        self.assertEqual(_seat_for(CharacterInShot(id="a", action="sit", seat="none"), A, free), seats.DEFAULT_SEAT)
        self.assertEqual(_seat_for(CharacterInShot(id="a", action="sit", seat="sofa"), A, baked), "sofa")

    def test_every_seat_draws(self):
        for kind in seats.SEATS:
            img = seats.render_seat_preview(kind, 200, 190)
            arr = np.asarray(img.toarray())
            rgb = arr[:, :, :3].astype(int)
            diff = np.abs(rgb - rgb[2, 2]).sum(axis=2)      # vs. the plain background colour
            self.assertGreater(int((diff > 40).sum()), 200, kind)


class SeatSchemaTests(unittest.TestCase):
    def test_llm_schema_has_seat_enum(self):
        from storytoon.script.llm_schema import storyboard_response_schema
        sch = storyboard_response_schema()
        cis = sch["properties"]["shots"]["items"]["properties"]["characters"]["items"]
        enum = cis["properties"]["seat"]["anyOf"][0]["enum"]
        self.assertIn("plastic_stool", enum)
        self.assertIn("none", enum)

    def test_postprocess_cleans_seat(self):
        from storytoon.script.postprocess import _clean_seat
        self.assertIsNone(_clean_seat("wooden_chair", "idle"))
        self.assertEqual(_clean_seat("chair", "sit"), "wooden_chair")
        self.assertEqual(_clean_seat("none", "sit"), "none")
        self.assertIsNone(_clean_seat("spaceship", "sit"))


class SeatRenderTests(unittest.TestCase):
    def test_sitting_shot_renders_with_seat(self):
        from storytoon.render.compositor import ShotRenderer
        from storytoon.schema import CharacterDef, CharacterInShot, LocationDef, Shot, Storyboard
        chars = [CharacterDef(id="a", name="A", asset_id="bao_ve")]
        locs = [LocationDef(id="l", name="room", time_of_day="day", asset_id="nha_phong_khach")]
        frames = {}
        for seat in ("none", "armchair"):
            shot = Shot(id="s", location="l", framing="medium", duration=1,
                        characters=[CharacterInShot(id="a", slot="center", action="sit", seat=seat)])
            r = ShotRenderer(shot, Storyboard(title="t", characters=chars, locations=locs, shots=[shot]), None,
                             validate_assets=False)
            # slot "center" của phòng khách không có ghế vẽ sẵn -> "none" vẫn được ghế mặc định
            self.assertEqual(r.actors[0].seat, seats.DEFAULT_SEAT if seat == "none" else seat)
            r.frame(3)
            frames[seat] = np.asarray(r.target.rgb()).astype(int)
        self.assertGreater(np.abs(frames["none"] - frames["armchair"]).sum(), 10000)


if __name__ == "__main__":
    unittest.main()
