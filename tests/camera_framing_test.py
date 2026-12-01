"""Góc máy giữ nhân vật trong khung: đầu theo tư thế thật (ngồi), trung cảnh vừa cả nhóm, lia/zoom không đẩy
nhân vật ra mép."""
import unittest

from storytoon.render.camera import (GROUP_MARGIN, SAFE_X, Rect, Subject, base_rect, camera_at,
                                     frame_violation)
from storytoon.render.compositor import ShotRenderer
from storytoon.schema import CharacterDef, CharacterInShot, LocationDef, Shot, Storyboard

BW, BH, ASPECT = 3840.0, 2160.0, 16 / 9


def _subj(i, x, y=1300.0):
    return Subject(i, x, 1800.0, x, y, y - 120, 700.0, 1)


def _sb(shot):
    chars = [CharacterDef(id="a", name="A", gender="female", age="young", asset_id="nu_tre_bob_khoac_jean"),
             CharacterDef(id="b", name="B", gender="male", age="young", asset_id="nam_tre_hoodie")]
    locs = [LocationDef(id="l", name="room", time_of_day="day", asset_id="nha_phong_khach")]
    return Storyboard(title="t", characters=chars, locations=locs, shots=[shot])


class CameraMathTest(unittest.TestCase):
    def test_medium_group_fits_everyone(self):
        subs = [_subj("a", 700), _subj("b", 3300)]
        r = base_rect("medium", BW, BH, ASPECT, subs, None)
        for s in subs:
            fx = (s.head_x - r.x) / r.w
            self.assertTrue(GROUP_MARGIN - 0.02 <= fx <= 1 - GROUP_MARGIN + 0.02, fx)

    def test_medium_close_pair_keeps_medium_size(self):
        subs = [_subj("a", 1700), _subj("b", 2200)]
        self.assertAlmostEqual(base_rect("medium", BW, BH, ASPECT, subs, None).w, BW * 0.55)

    def test_violation_and_strength(self):
        r = Rect(0, 0, 1000, 562)
        self.assertEqual(frame_violation(r, [(500, 200)]), 0.0)
        self.assertGreater(frame_violation(r, [(20, 200)]), 0.0)
        base = Rect(0, 0, BW, BH)
        still = camera_at("pan_left", base, 0.0, 4.0, BW, BH, 1, None, 0.0)
        moving = camera_at("pan_left", base, 0.0, 4.0, BW, BH, 1, None, 1.0)
        self.assertNotEqual(still.x, moving.x)
        self.assertEqual(camera_at("pan_left", base, 4.0, 4.0, BW, BH, 1, None, 0.0).x, still.x)


class ShotFramingTest(unittest.TestCase):
    def test_sitting_close_up_centres_real_head(self):
        shot = Shot(id="s", location="l", framing="extreme_close", camera="static", focus="a", duration=2,
                    characters=[CharacterInShot(id="a", slot="center", action="sit")])
        r = ShotRenderer(shot, _sb(shot), None, width=320, height=180, validate_assets=False)
        x, y = r.focus.head_at(1.0)
        cam = r.camera(1.0)
        self.assertTrue(0.3 <= (y - cam.y) / cam.h <= 0.6, (y - cam.y) / cam.h)
        self.assertTrue(0.3 <= (x - cam.x) / cam.w <= 0.7)

    def test_pan_never_pushes_people_out(self):
        shot = Shot(id="s", location="l", framing="wide", camera="pan_left", duration=3,
                    characters=[CharacterInShot(id="a", slot="far_left"), CharacterInShot(id="b", slot="far_right")])
        r = ShotRenderer(shot, _sb(shot), None, width=320, height=180, validate_assets=False)
        for i in range(7):
            t = r.duration * i / 6
            cam = r.camera(t)
            for a in r.scene_actors:
                hx, _ = a.head_at(t)
                self.assertGreaterEqual((hx - cam.x) / cam.w, SAFE_X - 0.06, (a.cis.id, t))
                self.assertLessEqual((hx - cam.x) / cam.w, 1 - SAFE_X + 0.06, (a.cis.id, t))


if __name__ == "__main__":
    unittest.main()
