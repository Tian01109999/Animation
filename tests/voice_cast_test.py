import tempfile
import unittest
from pathlib import Path

from storytoon.audio import voice_cast
from storytoon.audio.timing import build_voice_map
from storytoon.schema import CharacterDef, Storyboard

TCFG = {"engine": "edge", "language": "vi", "rate": "+10%", "auto_vary": True,
        "default_male": "vi-VN-NamMinhNeural", "default_female": "vi-VN-HoaiMyNeural",
        "narrator_voice": "vi-VN-NamMinhNeural"}


def _sb():
    return Storyboard(title="t", shots=[], locations=[], characters=[
        CharacterDef(id="lan", name="Lan", gender="female"),
        CharacterDef(id="nam", name="Nam", gender="male")])


class VoiceCastTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_default_follows_ai(self):
        auto = build_voice_map(_sb(), TCFG)
        self.assertEqual(auto["lan"].voice, "vi-VN-HoaiMyNeural")
        self.assertEqual(build_voice_map(_sb(), TCFG, voice_cast.active(self.dir, "edge", "vi")), auto)

    def test_override_used_exactly(self):
        voice_cast.set_voice(self.dir, "lan", "vi-VN-NamMinhNeural", "edge", "vi")
        vm = build_voice_map(_sb(), TCFG, voice_cast.active(self.dir, "edge", "vi"))
        self.assertEqual((vm["lan"].voice, vm["lan"].rate, vm["lan"].pitch), ("vi-VN-NamMinhNeural", "+10%", "+0Hz"))
        self.assertEqual(vm["nam"].voice, "vi-VN-NamMinhNeural")
        st = voice_cast.state(_sb(), self.dir, TCFG)
        lan = next(c for c in st["characters"] if c["id"] == "lan")
        self.assertEqual(lan["voice"], "vi-VN-NamMinhNeural")
        self.assertIn("Hoài My", lan["auto"])
        voice_cast.set_voice(self.dir, "lan", None, "edge", "vi")      # về mặc định
        self.assertEqual(voice_cast.load(self.dir), {})

    def test_invalid_voice_rejected_and_stale_ignored(self):
        with self.assertRaises(ValueError):
            voice_cast.set_voice(self.dir, "lan", "khong-co", "edge", "vi")
        voice_cast.set_voice(self.dir, "lan", "vi-VN-HoaiMyNeural", "edge", "vi")
        self.assertEqual(voice_cast.active(self.dir, "edge", "th"), {})     # đổi ngôn ngữ -> quay về mặc định
        st = voice_cast.state(_sb(), self.dir, {**TCFG, "language": "th"})
        self.assertTrue(next(c for c in st["characters"] if c["id"] == "lan")["stale"])


if __name__ == "__main__":
    unittest.main()
