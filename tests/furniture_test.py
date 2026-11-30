import math
import unittest

import skia

from storytoon.render import furniture
from storytoon.schema import CharacterInShot, Line, Shot, ShotProp, Storyboard
from storytoon.script.llm_schema import storyboard_response_schema
from storytoon.script.postprocess import finalize


class FurnitureTest(unittest.TestCase):
    def test_every_prop_draws(self):
        s = skia.Surface(400, 400)
        c = s.getCanvas()
        for k in [*furniture.TABLES, *furniture.ITEMS]:
            furniture.draw_prop(c, k, 200, 380, 0.5, ["mug", "beer_bottle"])
        self.assertEqual(furniture.resolve("Beer"), "beer_bottle")
        self.assertEqual(furniture.resolve("table"), "dining_table")
        self.assertIsNone(furniture.resolve("spaceship"))

    def test_finalize_cleans_props(self):
        shot = Shot(id="s1", location="quan_an", lines=[Line(text="Cả nhóm ngồi nhậu.")],
                    characters=[CharacterInShot(id="a", action="sit"), CharacterInShot(id="b", action="sit")],
                    props=[ShotProp(kind="street_table", items=["beer", "rocket", "glass", "table"], slot="xx"),
                           ShotProp(kind="dining_table"), ShotProp(kind="unknown_thing")])
        sb = finalize(Storyboard(title="t", characters=[], locations=[], shots=[shot]))
        props = sb.shots[0].props
        self.assertEqual([p.kind for p in props], ["plastic_table"])
        self.assertEqual(props[0].items, ["beer_bottle", "water_glass"])
        self.assertIsNone(props[0].slot)

    def test_daily_items_and_floor_split(self):
        for k in ("rice_bowl", "thermos", "old_tv", "laptop", "candle", "standing_fan", "broom", "sandals"):
            self.assertIn(k, furniture.ITEMS)
        self.assertIn("standing_fan", furniture.FLOOR_ITEMS)
        self.assertNotIn("standing_fan", furniture.TABLE_ITEMS)
        self.assertEqual(furniture.resolve("Bowl"), "rice_bowl")
        self.assertEqual(furniture.resolve("fan"), "standing_fan")
        # quạt cây nằm trong items của bàn -> chuyển thành đạo cụ đứng riêng
        shot = Shot(id="s1", location="phong", lines=[Line(text="Bữa cơm.")],
                    characters=[CharacterInShot(id="a", action="sit")],
                    props=[ShotProp(kind="dining_table", items=["rice_bowl", "fan", "plate"])])
        sb = finalize(Storyboard(title="t", characters=[], locations=[], shots=[shot]))
        props = sb.shots[0].props
        self.assertEqual(props[0].items, ["rice_bowl", "plate_food"])
        self.assertEqual([p.kind for p in props[1:]], ["standing_fan"])

    def test_llm_schema_lists_props(self):
        shot = storyboard_response_schema()["properties"]["shots"]["items"]["properties"]
        prop = shot["props"]["items"]["properties"]
        self.assertIn("dining_table", prop["kind"]["enum"])
        self.assertIn("beer_bottle", prop["items"]["items"]["enum"])


class CoverMouthTest(unittest.TestCase):
    def test_hand_reaches_mouth_with_raised_forearm(self):
        from pathlib import Path

        from storytoon.paths import CHARACTERS
        from storytoon.render import rig as rig_mod
        from storytoon.render.actions import Animator, ik_anchor
        rig = rig_mod._load_cached.__wrapped__(str(Path(CHARACTERS) / "nu_hoc_sinh_toc_dai"), 0)
        anim = Animator(rig, CharacterInShot(id="x", action="cover_mouth"), "s", [], 2.0)
        st = anim.frame(1.0)
        bm, _ = rig.solve(st.pose)
        ex, ey = bm["arm_r_low"].mapXY(*rig.bones["arm_r_low"].pivot)
        wx, wy = bm["hand_r"].mapXY(*rig.bones["hand_r"].pivot)
        mx, my = ik_anchor(rig, "mouth", 1)
        self.assertLess(math.dist((wx, wy), (mx, my)), 0.08 * rig.height)        # cổ tay ngay dưới miệng
        angle = abs(math.degrees(math.atan2(wy - ey, wx - ex)))
        self.assertGreater(angle, 55)        # cẳng tay dựng lên, không nằm ngang vắt qua mặt
        self.assertLess(angle, 125)


if __name__ == "__main__":
    unittest.main()
