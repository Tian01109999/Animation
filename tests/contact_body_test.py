"""Tương tác chạm (đi tới sát người kia) + thi thể giữ nguyên chỗ trong cùng bối cảnh — logic chung mọi phim."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storytoon.render import contact, lie_pair, together
from storytoon.schema import CharacterDef, CharacterInShot as C, Line, Shot, Storyboard
from storytoon.script import lying


def _sb(shots):
    chars = [CharacterDef(id="an", name="An"), CharacterDef(id="binh", name="Bình"),
             CharacterDef(id="cuc", name="Cúc")]
    return Storyboard(title="t", characters=chars, shots=shots)


def _shot(sid, chars, text="", loc="phong", framing="medium"):
    return Shot(id=sid, location=loc, framing=framing, characters=chars,
                lines=[Line(text=text)] if text else [])


class ContactTests(unittest.TestCase):
    def test_hug_body_named_in_pose(self):
        s = _shot("s1", [C(id="an", slot="left", action="kneel", pose="quỳ sát bên Bình, ôm lấy bạn"),
                         C(id="binh", slot="right", action="dead")])
        self.assertEqual(contact.pairs(s, _sb([s])), {"an": ("binh", True)})

    def test_narration_after_name(self):
        s = _shot("s1", [C(id="an", slot="left"), C(id="binh", slot="right", action="dead")],
                  "An lao tới ôm lấy thi thể, gào khóc.")
        self.assertEqual(contact.pairs(s, _sb([s]))["an"][0], "binh")

    def test_strong_verb_single_other(self):
        s = _shot("s1", [C(id="an", slot="left", pose="nắm chặt tay"), C(id="binh", slot="right")])
        self.assertEqual(contact.pairs(s, _sb([s])), {"an": ("binh", False)})

    def test_self_directed_not_contact(self):
        sb = _sb([])
        for pose, text in (("khom người ôm bụng", ""), ("tay vuốt cằm", "An đưa tay vuốt cằm."),
                           ("", "An hỏi tôi đã kết hôn chưa."), ("dõi theo Bình từ bên giường", ""),
                           ("", "An bắt chước tiếng mèo chạm đất.")):
            s = _shot("s1", [C(id="an", slot="left", pose=pose), C(id="binh", slot="right")], text)
            self.assertEqual(contact.pairs(s, sb), {}, (pose, text))

    def test_near_word_needs_name(self):
        s = _shot("s1", [C(id="an", slot="left", pose="đứng sát vách"), C(id="binh", slot="right")])
        self.assertEqual(contact.pairs(s, _sb([s])), {})
        s.characters[0].pose = "đứng sát Bình"
        self.assertEqual(contact.pairs(s, _sb([s])), {"an": ("binh", False)})

    def test_sitting_or_lying_mover_ignored(self):
        s = _shot("s1", [C(id="an", slot="left", action="sit", pose="ôm Bình"), C(id="binh", slot="right")])
        self.assertEqual(contact.pairs(s, _sb([s])), {})


class KeepBodyTests(unittest.TestCase):
    def test_body_keeps_slot_and_facing(self):
        shots = [_shot("s1", [C(id="an", slot="left"), C(id="binh", slot="center", action="dead", facing="left")],
                       "An phát hiện Bình chết."),
                 _shot("s2", [C(id="cuc", slot="left"), C(id="binh", slot="right", action="dead", facing="right")]),
                 _shot("s3", [C(id="binh", slot="left", action="dead"), C(id="an", slot="center")])]
        sb = lying.keep_bodies(_sb(shots))
        for s in sb.shots:
            b = next(c for c in s.characters if c.id == "binh")
            self.assertEqual((b.slot, b.facing), ("center", "left"), s.id)
        # người đứng trùng chỗ xác ở s3 được đổi sang chỗ AI ghi cho xác
        self.assertEqual(next(c for c in sb.shots[2].characters if c.id == "an").slot, "left")

    def test_witnessed_body_stays_in_wide_medium_shots(self):
        shots = [_shot("s1", [C(id="an", slot="left"), C(id="binh", slot="center", action="dead")]),
                 _shot("s2", [C(id="an", slot="left"), C(id="cuc", slot="right")]),
                 _shot("s3", [C(id="an", slot="left")], framing="close"),
                 _shot("s4", [C(id="cuc", slot="right")], loc="san"),
                 _shot("s5", [C(id="an", slot="left")])]
        sb = lying.keep_bodies(_sb(shots))
        has = [any(c.id == "binh" for c in s.characters) for s in sb.shots]
        self.assertEqual(has, [True, True, False, False, True])

    def test_summary_shot_body_not_repeated(self):
        """Lời kể tóm tắt "Bình đã chết" — người chết nằm một mình, không ai chứng kiến: không thêm vào shot sau."""
        shots = [_shot("s1", [C(id="binh", slot="center", action="dead")], "Bình đã chết."),
                 _shot("s2", [C(id="an", slot="left", action="sit")])]
        sb = lying.keep_bodies(_sb(shots))
        self.assertFalse(any(c.id == "binh" for c in sb.shots[1].characters))

    def test_moving_body_sets_new_place(self):
        shots = [_shot("s1", [C(id="an", slot="left"), C(id="binh", slot="center", action="dead")]),
                 _shot("s2", [C(id="an", slot="left"), C(id="binh", slot="right", action="dead")],
                       "An khiêng xác Bình ra góc phòng."),
                 _shot("s3", [C(id="an", slot="left"), C(id="binh", slot="center", action="dead")])]
        sb = lying.keep_bodies(_sb(shots))
        self.assertEqual([next(c for c in s.characters if c.id == "binh").slot for s in sb.shots],
                         ["center", "right", "right"])

    def test_standing_up_clears_lock(self):
        shots = [_shot("s1", [C(id="an", slot="left"), C(id="binh", slot="center", action="sleep")]),
                 _shot("s2", [C(id="binh", slot="right", action="idle")]),
                 _shot("s3", [C(id="an", slot="left"), C(id="binh", slot="right", action="sleep")])]
        sb = lying.keep_bodies(_sb(shots))
        self.assertEqual(next(c for c in sb.shots[2].characters if c.id == "binh").slot, "right")


class LiePairTests(unittest.TestCase):
    def _sb2(self, shots):
        chars = [CharacterDef(id="dung", name="Trưởng thôn Dũng", gender="male"),
                 CharacterDef(id="vo", name="Vợ ông Dũng", gender="female"),
                 CharacterDef(id="lan", name="Lan", gender="female"), CharacterDef(id="thu", name="Thu", gender="female")]
        return Storyboard(title="t", characters=chars, shots=shots)

    def test_stack_man_on_top(self):
        s = _shot("s1", [C(id="dung", slot="left", action="lie"), C(id="lan", slot="right", action="dead")],
                  "Một người đàn ông đang nằm đè lên một cô gái.")
        self.assertEqual(lie_pair.pairs(s, self._sb2([s])), [("lan", "dung", "stack")])

    def test_spouses_share_bed(self):
        s = _shot("s1", [C(id="dung", slot="left", action="sleep"), C(id="vo", slot="right", action="sleep")],
                  "Bên trong tối om.", loc="phong_ngu")
        self.assertEqual(lie_pair.pairs(s, self._sb2([s])), [("dung", "vo", "beside")])
        self.assertTrue(lie_pair.couple(self._sb2([]), "vo", "dung"))

    def test_together_words_in_neighbour_shot(self):
        a = _shot("s1", [C(id="lan", slot="left", action="sleep"), C(id="thu", slot="right", action="sleep")])
        b = _shot("s2", [], "Hai chị em ôm nhau ngủ.")
        self.assertEqual(lie_pair.pairs(a, self._sb2([a, b])), [("lan", "thu", "beside")])

    def test_friends_lying_together_by_default(self):
        s = _shot("s1", [C(id="lan", slot="left", action="lie", facing="right"),
                         C(id="thu", slot="right", action="lie", facing="left", pose="nằm trên bãi cỏ")],
                  "Hai đứa nằm ngắm sao.")
        self.assertEqual(lie_pair.pairs(s, self._sb2([s])), [("lan", "thu", "beside")])

    def test_separate_beds_not_merged(self):
        a = _shot("s1", [C(id="lan", slot="left", action="sleep", pose="nằm ngủ trên giường"),
                         C(id="thu", slot="right", action="sleep", pose="nằm ngủ trên giường")],
                  "Lan và Thu ngủ say.")
        b = _shot("s2", [C(id="lan", slot="left", action="lie")], "Giường bên kia khẽ động.")
        self.assertEqual(lie_pair.pairs(a, self._sb2([a])), [])          # trên giường, không dấu hiệu nằm chung
        a.characters[0].pose = a.characters[1].pose = "nằm dưới sàn"
        self.assertEqual(lie_pair.pairs(a, self._sb2([a, b])), [])       # "giường bên kia" ở shot kế -> không ghép


class WalkTogetherTests(unittest.TestCase):
    def test_same_direction_walkers_grouped(self):
        s = _shot("s1", [C(id="an", slot="left", action="walk", facing="right"),
                         C(id="binh", slot="right", action="walk", facing="right")], "Hai đứa rón rén ra khỏi nhà.")
        self.assertEqual(together.groups(s, _sb([s])), [(["an", "binh"], "right")])

    def test_opposite_direction_needs_together_words(self):
        s = _shot("s1", [C(id="an", slot="left", action="walk", facing="right"),
                         C(id="binh", slot="right", action="walk", facing="left")], "Hai người lướt qua nhau.")
        self.assertEqual(together.groups(s, _sb([s])), [])
        s.lines = [Line(text="Khoảng hai giờ sáng, chúng tôi đến nơi.")]
        self.assertEqual(together.groups(s, _sb([s])), [(["an", "binh"], "right")])

    def test_chase_not_grouped(self):
        s = _shot("s1", [C(id="an", slot="left", action="run", facing="right"),
                         C(id="binh", slot="right", action="run", facing="right")], "An đuổi theo Bình.")
        self.assertEqual(together.groups(s, _sb([s])), [])

    def test_single_walker_or_standing(self):
        s = _shot("s1", [C(id="an", slot="left", action="walk"), C(id="binh", slot="right", action="idle")])
        self.assertEqual(together.groups(s, _sb([s])), [])


if __name__ == "__main__":
    unittest.main()
