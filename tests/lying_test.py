"""Người nằm (ngủ / bất tỉnh / chết): hình học nằm theo từng puppet, mắt nhắm, bất động, chỗ nằm, chuẩn hoá storyboard."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from storytoon.render.actions import Animator, load_action  # noqa: E402
from storytoon.render.rig import Rig  # noqa: E402
from storytoon.schema import (CharacterDef, CharacterInShot, Line, LocationDef, Shot,  # noqa: E402
                              Storyboard)
from storytoon.script import vocab  # noqa: E402
from storytoon.script.lying import classify, normalize  # noqa: E402

RIGS = ("bao_ve", "ba_chu_nha_tro_kinh_tron", "be_gai")


def _sb(shots, names=(("lan", "Lan"), ("thu", "Thu"), ("hoang", "Hoàng"))):
    return Storyboard(title="t", characters=[CharacterDef(id=i, name=n, gender="female", age="young")
                                             for i, n in names],
                      locations=[LocationDef(id="phong", name="Phòng")], shots=shots)


def _shot(sid, text, chars=()):
    return Shot(id=sid, location="phong", characters=list(chars), lines=[Line(speaker="narrator", text=text)])


class LyingGeometryTests(unittest.TestCase):
    def test_actions_registered(self):
        for a in ("lie", "sleep", "dead"):
            self.assertIn(a, vocab.ACTIONS)
            self.assertTrue(load_action(a).lie, a)
        self.assertEqual(load_action("dead").eyes, "closed")
        self.assertTrue(load_action("dead").still)
        self.assertEqual(load_action("sleep").eyes, "closed")
        self.assertIsNone(load_action("lie").eyes)

    def test_body_is_horizontal_and_rests_on_floor_for_every_puppet(self):
        for cid in RIGS:
            rig = Rig.load(cid)
            if rig is None:
                continue
            for act in ("lie", "sleep", "dead"):
                with self.subTest(cid=cid, act=act):
                    an = Animator(rig, CharacterInShot(id="x", action=act), "s", [], 3.0)
                    self.assertTrue(an.lying)
                    l, t, r, b = rig.posed_bbox(an.frame(1.0).pose)
                    rx, ry = rig.root_pivot
                    self.assertGreater(r - l, 2.0 * (b - t), "chưa nằm ngang")
                    self.assertLess(abs(b - ry), 0.04 * rig.height, "lưng không chạm sàn")
                    self.assertLess(abs((l + r) / 2 - rx), 0.08 * rig.height, "thân không nằm giữa chỗ nằm")

    def test_sleep_and_dead_close_eyes_and_dead_does_not_breathe(self):
        rig = Rig.load("bao_ve")
        dead = Animator(rig, CharacterInShot(id="x", action="dead"), "s", [], 4.0)
        sleep = Animator(rig, CharacterInShot(id="x", action="sleep"), "s", [], 4.0)
        for t in (0.0, 0.08, 1.3, 2.9):
            self.assertEqual(dead.eyes(t), "closed")
            self.assertEqual(sleep.eyes(t), "closed")
        def torso(an, t):
            p = an.frame(t).pose.get("torso")
            return (p.sx, p.sy) if p else (1.0, 1.0)
        self.assertEqual(torso(dead, 0.4), torso(dead, 1.9))
        s1, s2 = sleep.frame(0.4).pose["torso"], sleep.frame(1.9).pose["torso"]
        self.assertNotEqual(s1.sy, s2.sy)

    def test_upright_mode_for_hospital_bed_keeps_body_vertical(self):
        rig = Rig.load("bao_ve")
        an = Animator(rig, CharacterInShot(id="x", action="dead"), "s", [], 3.0, lie_mode="upright")
        self.assertFalse(an.lying)
        self.assertEqual(an.eyes(1.0), "closed")


class LyingSlotTests(unittest.TestCase):
    def _renderer_slot(self, loc, text, action):
        from storytoon.render.compositor import ShotRenderer
        sb = Storyboard(title="t", characters=[CharacterDef(id="x", name="X", gender="male", age="adult",
                                                            asset_id="bao_ve")],
                        locations=[LocationDef(id="L", name="L", asset_id=loc)], shots=[])
        shot = Shot(id="z", location="L", framing="medium", camera="static",
                    characters=[CharacterInShot(id="x", action=action)], lines=[Line(speaker="narrator", text=text)])
        r = ShotRenderer(shot, sb.model_copy(update={"shots": [shot]}), None, width=320, height=180, fps=5,
                         validate_assets=False, watermark="")
        return r.actors[0], r.focus

    def test_bed_sofa_floor_and_hospital(self):
        a, _ = self._renderer_slot("phong_ngu_tro", "Anh nằm ngủ trên giường.", "sleep")
        self.assertEqual((round(a.slot.x), round(a.slot.y)), (780, 1376))
        self.assertTrue(a.subject.lying)
        a, _ = self._renderer_slot("phong_ngu_tro", "Anh nằm gục dưới sàn nhà.", "dead")
        self.assertNotEqual(round(a.slot.y), 1376)
        a, _ = self._renderer_slot("phong_icu", "Ông nằm bất tỉnh trên giường bệnh.", "dead")
        self.assertFalse(a.anim.lying)
        self.assertIsNotNone(a.slot.clip_bottom)
        self.assertGreater(a.slot.y, a.slot.clip_bottom)
        # người nằm trên giường không dài quá chỗ nằm
        a, _ = self._renderer_slot("nha_phong_khach", "Ông ngủ trên sofa.", "sleep")
        self.assertLessEqual(a.anim.lie_root["len"] * a.k, 1040)


class NormalizeTests(unittest.TestCase):
    def test_classify(self):
        self.assertEqual(classify("Nằm bất động dưới đất"), "dead")
        self.assertEqual(classify("Nằm ngủ say trên giường"), "sleep")
        self.assertEqual(classify("nằm trên giường", "Cô đã tắt thở."), "dead")
        self.assertEqual(classify("nằm nhìn trần nhà"), "lie")

    def test_pose_text_turns_standing_into_lying_but_not_sitting(self):
        sb = _sb([_shot("s1", "Linh nằm dưới đất.", [CharacterInShot(id="lan", action="idle",
                                                                    pose="Nằm bất động dưới đất")]),
                  _shot("s2", "Lan ngồi dậy.", [CharacterInShot(id="lan", action="idle", pose="Ngồi tựa đầu giường")])])
        normalize(sb)
        self.assertEqual(sb.shots[0].characters[0].action, "dead")
        self.assertEqual(sb.shots[1].characters[0].action, "idle")

    def test_empty_shot_gets_the_lying_character_and_context_decides_dead(self):
        sb = _sb([_shot("s1", "Lan đang nằm trên giường, không mặc quần áo."),
                  _shot("s2", "Cô đã tắt thở."),
                  _shot("s3", "Vào một đêm nọ, Thu đang ngủ lơ mơ."),
                  _shot("s4", "Tối qua, bạn trai Lan vẫn nằm ngay bên cạnh cô.")])
        normalize(sb)
        self.assertEqual([(c.id, c.action) for c in sb.shots[0].characters], [("lan", "dead")])
        self.assertIn("giường", sb.shots[0].characters[0].pose)
        self.assertEqual([(c.id, c.action) for c in sb.shots[2].characters], [("thu", "sleep")])
        self.assertEqual(sb.shots[3].characters, [], "bạn trai Lan nằm, không phải Lan")

    def test_body_mention_adds_corpse_in_free_slot_reusing_bed(self):
        sb = _sb([_shot("s1", "Lan đang nằm trên giường. Cô đã tắt thở."),
                  _shot("s2", "Vừa nhìn thấy thi thể của Lan,", [CharacterInShot(id="thu", action="scared",
                                                                                slot="center")])])
        normalize(sb)
        added = [c for c in sb.shots[1].characters if c.id == "lan"]
        self.assertEqual(len(added), 1)
        self.assertEqual(added[0].action, "dead")
        # thi thể giữ đúng chỗ nằm ở shot trước (keep_bodies); người đứng trùng chỗ được đổi sang chỗ trống
        self.assertEqual(added[0].slot, sb.shots[0].characters[0].slot)
        thu = next(c for c in sb.shots[1].characters if c.id == "thu")
        self.assertNotEqual(thu.slot, added[0].slot)
        self.assertIn("giường", added[0].pose)

    def test_insert_shots_untouched_and_idempotent(self):
        sb = _sb([Shot(id="s1", location="insert:black_frame_text", lines=[Line(text="Lan đang nằm trên giường.")]),
                  _shot("s2", "Thu đang ngủ.")])
        normalize(sb)
        normalize(sb)
        self.assertEqual(sb.shots[0].characters, [])
        self.assertEqual(len(sb.shots[1].characters), 1)


if __name__ == "__main__":
    unittest.main()
