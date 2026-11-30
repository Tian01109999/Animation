import unittest

from storytoon.schema import CharacterInShot, Line, Shot, Storyboard
from storytoon.script.blank_shots import fill_blank_shots, is_blank


def _sb(shots):
    return Storyboard(title="t", characters=[], locations=[], shots=shots)


def _scene(sid, loc="nha_hang", camera="push_in_slow"):
    return Shot(id=sid, location=loc, framing="medium", camera=camera, focus="vy", sfx=["restaurant"],
                effects=["flash", "rain"],
                characters=[CharacterInShot(id="vy", slot="left", action="sit", expression="happy")],
                lines=[Line(speaker="narrator", text="Cảnh " + sid)])


def _blank(sid):
    return Shot(id=sid, location="insert:black_frame_text", lines=[Line(speaker="narrator", text="Không nghe máy.")],
                subtitle="Không nghe máy.")


class BlankShotsTest(unittest.TestCase):
    def test_blank_continues_previous_scene(self):
        sb = _sb([_scene("s1"), _blank("s2"), _scene("s3", "ky_tuc_xa")])
        self.assertEqual(fill_blank_shots(sb), ["s2"])
        s2 = sb.shots[1]
        self.assertFalse(is_blank(s2))
        self.assertEqual(s2.location, "nha_hang")
        self.assertEqual([c.id for c in s2.characters], ["vy"])
        self.assertEqual((s2.framing, s2.camera, s2.focus), ("medium", "static", "vy"))
        self.assertEqual(s2.effects, ["rain"])           # lóe trắng không lặp lại
        self.assertEqual(s2.sfx, ["restaurant"])         # tiếng nền chạy tiếp
        self.assertEqual(s2.subtitle, "Không nghe máy.")  # lời + phụ đề giữ nguyên
        self.assertIsNot(s2.characters[0], sb.shots[0].characters[0])

    def test_consecutive_and_leading_blanks(self):
        sb = _sb([_blank("s1"), _scene("s2", "san"), _blank("s3"), _blank("s4")])
        fill_blank_shots(sb)
        self.assertEqual([s.location for s in sb.shots], ["san"] * 4)

    def test_all_blank_left_alone(self):
        sb = _sb([_blank("s1")])
        self.assertEqual(fill_blank_shots(sb), [])

    def test_other_inserts_untouched(self):
        sb = _sb([_scene("s1"), Shot(id="s2", location="insert:phone_chat")])
        self.assertEqual(fill_blank_shots(sb), [])
        self.assertEqual(sb.shots[1].location, "insert:phone_chat")


if __name__ == "__main__":
    unittest.main()
