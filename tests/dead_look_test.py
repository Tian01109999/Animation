import unittest

import skia

from storytoon.render.post import graded_paint, lifeless_paint
from storytoon.schema import CharacterInShot, Line, Shot, Storyboard
from storytoon.script.lying import normalize


class DeadLookTest(unittest.TestCase):
    def test_lifeless_paint_is_grayscale(self):
        s = skia.Surface(4, 4)
        c = s.getCanvas()
        c.clear(skia.ColorTRANSPARENT)
        p = lifeless_paint(graded_paint("night", True))     # giống compositor: chỉnh màu đêm rồi đen trắng
        p.setColor(skia.ColorSetRGB(220, 40, 30))
        c.drawRect(skia.Rect.MakeWH(4, 4), p)
        px = s.makeImageSnapshot().toarray()[1, 1]
        r, g, b = int(px[0]), int(px[1]), int(px[2])
        self.assertLessEqual(max(r, g, b) - min(r, g, b), 2)

    def test_dead_expression_forced_neutral(self):
        shot = Shot(id="s1", location="phong", lines=[Line(text="...")],
                    characters=[CharacterInShot(id="lan", action="dead", expression="sad")])
        sb = Storyboard(title="t", characters=[], locations=[], shots=[shot])
        normalize(sb)
        self.assertEqual(sb.shots[0].characters[0].expression, "neutral")


if __name__ == "__main__":
    unittest.main()
