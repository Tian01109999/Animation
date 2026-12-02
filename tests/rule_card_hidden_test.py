"""Thẻ luật (rule_card): vẫn giữ trong storyboard / logic chia cảnh nhưng KHÔNG hiển thị trên hình."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storytoon.render import film, overlays
from storytoon.schema import Overlay, Shot, Storyboard
from storytoon.script import prompts, vocab


class RuleCardHiddenTests(unittest.TestCase):
    def test_not_drawn(self):
        shot = Shot(id="s001", location="x", overlays=[Overlay(kind="rule_card", title="Không mở cửa", subtitle="Luật số 1")])
        sb = Storyboard(title="t", shots=[shot])
        ov = overlays.build_overlays(shot, sb, [], 2.5, 1280, 720, lambda *a: None, watermark=None)
        self.assertEqual([l for l in ov.layers if l.kind == "rule_card"], [])

    def test_logic_kept(self):
        self.assertIn("rule_card", vocab.OVERLAY_KINDS)                  # AI vẫn được đánh dấu luật khi chia cảnh
        self.assertIn('subtitle = "Luật số N"', prompts.SYSTEM_PROMPT)
        self.assertIn("กฎข้อที่ N", prompts.system_prompt("th"))

    def test_old_shots_rerendered(self):
        """Shot có thẻ luật thêm khoá "rule_card": "hidden" vào hash (video cũ còn thẻ được dựng lại); shot khác
        không có khoá này (hash giữ nguyên)."""
        from unittest.mock import patch
        plain = Shot(id="s001", location="insert:none")
        ruled = plain.model_copy(update={"overlays": [Overlay(kind="rule_card", title="x")]})
        seen = []
        real = film.json.dumps

        def spy(obj, *a, **k):
            if isinstance(obj, dict) and "shot" in obj:
                seen.append(obj)
            return real(obj, *a, **k)
        with tempfile.TemporaryDirectory() as d, patch.object(film.json, "dumps", side_effect=spy):
            for s in (plain, ruled):
                film.shot_hash(s, Storyboard(title="t", shots=[s]), Path(d), 1280, 720, 30, 60, "libx264")
        self.assertNotIn("rule_card", seen[0])
        self.assertEqual(seen[1].get("rule_card"), "hidden")


if __name__ == "__main__":
    unittest.main()
