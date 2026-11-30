"""New actions: arm IK targets per puppet, ground drop for kneel/squat, held phone, vocab wiring."""
from __future__ import annotations

import math
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from storytoon.paths import ACTIONS  # noqa: E402
from storytoon.render.actions import Animator, ik_anchor, load_action, solve_arm_ik  # noqa: E402
from storytoon.render.rig import Rig  # noqa: E402
from storytoon.schema import CharacterInShot  # noqa: E402
from storytoon.script import vocab  # noqa: E402

NEW = ("run", "kneel", "squat", "lie", "phone_call", "cover_mouth", "cover_face", "pray", "cross_arms",
       "hand_on_chest", "think", "facepalm", "hold_head")
RIGS = ("bao_ve", "ba_chu_nha_tro_kinh_tron", "be_gai")


def _hand_center(rig: Rig, anim: Animator, t: float, side: str) -> tuple[float, float]:
    st = anim.frame(t)
    bm, _ = rig.solve(st.pose)
    wx, wy = rig.bones[f"hand_{side}"].pivot
    low = rig.bones[f"arm_{side}_low"].pivot
    L2 = math.dist(low, (wx, wy))
    p = bm[f"hand_{side}"].mapXY(wx, wy + 0.45 * L2)
    return p.x(), p.y()


class NewActionTests(unittest.TestCase):
    def test_files_and_vocab(self):
        for a in NEW:
            self.assertTrue((ACTIONS / f"{a}.json").is_file(), a)
            self.assertIn(a, vocab.ACTIONS)
            self.assertEqual(load_action(a).name, a)

    def test_ik_reaches_face_on_every_puppet(self):
        for cid in RIGS:
            rig = Rig.load(cid)
            if rig is None:
                continue
            hw = rig.head_box[2] - rig.head_box[0]
            for act, target in (("cover_mouth", "mouth"), ("facepalm", "forehead"), ("phone_call", "ear")):
                with self.subTest(cid=cid, act=act):
                    an = Animator(rig, CharacterInShot(id="x", action=act), "s", [], 3.0)
                    hx, hy = _hand_center(rig, an, 2.0, "r")
                    side = 1
                    tx, ty = ik_anchor(rig, target, side)
                    self.assertLess(math.dist((hx, hy), (tx, ty)), 0.6 * hw, (hx, hy, tx, ty))

    def test_ground_drop_keeps_feet_on_floor(self):
        rig = Rig.load("bao_ve")
        for act in ("kneel", "squat"):
            an = Animator(rig, CharacterInShot(id="x", action=act), "s", [], 3.0)
            self.assertGreater(an.sit_drop, 60, act)

    def test_raise_starts_at_rest(self):
        rig = Rig.load("bao_ve")
        an = Animator(rig, CharacterInShot(id="x", action="cover_mouth"), "s", [], 3.0)
        r0 = an.frame(0.0).pose.get("arm_r_up")
        r1 = an.frame(1.0).pose.get("arm_r_up")
        self.assertLess(abs(r0.r if r0 else 0.0), 5)
        self.assertGreater(abs(r1.r), 40)

    def test_library_accepts_new_actions(self):
        from storytoon import asset_library
        from storytoon.schema import CharacterDef
        entry = {"ready": True, "gender": "male", "age": "adult", "actions": list(asset_library.DEFAULT_ACTIONS)}
        ch = CharacterDef(id="a", name="A", gender="male", age="adult")
        self.assertTrue(asset_library._compatible(ch, entry, {"kneel", "phone_call", "run"}))
        bust = {"ready": True, "gender": "male", "age": "adult", "actions": ["idle", "talk"]}
        self.assertFalse(asset_library._compatible(ch, bust, {"kneel"}))

    def test_think_support_arm_hangs_down_under_the_chin_arm(self):
        for cid in RIGS:
            rig = Rig.load(cid)
            if rig is None:
                continue
            an = Animator(rig, CharacterInShot(id="x", action="think"), "s", [], 3.0)
            bm, _ = rig.solve(an.frame(2.0).pose)
            S = rig.bones["arm_l_up"].pivot
            L1 = math.dist(S, rig.bones["arm_l_low"].pivot)
            E = rig.point(bm, "arm_l_low", rig.bones["arm_l_low"].pivot)
            W = rig.point(bm, "hand_l", rig.bones["hand_l"].pivot)
            Er = rig.point(bm, "arm_r_low", rig.bones["arm_r_low"].pivot)
            with self.subTest(cid=cid):
                self.assertGreater(E[1] - S[1], 0.7 * L1, "khuỷu tay đỡ phải buông xuống, không nâng ngang vai")
                self.assertLess(abs(W[1] - E[1]), 0.35 * L1, "cẳng tay đỡ nằm ngang bụng")
                self.assertLess(abs(W[1] - Er[1]), 0.5 * L1, "bàn tay đỡ ở ngay dưới khuỷu tay chống cằm")

    def test_ik_solver_symmetric(self):
        rig = Rig.load("bao_ve")
        a = solve_arm_ik(rig, "arm_r", {"to": "chest", "hand_abs": -90})
        b = solve_arm_ik(rig, "arm_l", {"to": "chest", "hand_abs": -90})
        self.assertAlmostEqual(a["arm_r_up"], -b["arm_l_up"], delta=6)


if __name__ == "__main__":
    unittest.main()
