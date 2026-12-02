"""Project tiếng Thái: ngôn ngữ theo project, chữ Thái (Sarabun + sắp chữ + tách từ), nhịp đọc, giọng trộn CapCut/Edge,
prompt tiếng Thái, đối chiếu tên Thái — và project tiếng Việt không đổi hành vi."""
from pathlib import Path
import json
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storytoon import lang, pipeline
from storytoon.audio import timing, tts, voice_cast, voices
from storytoon.schema import CharacterDef, CharacterInShot, Line, Shot, Storyboard

TH = "ผู้ใหญ่บ้านที่นี่กำลังเดินไปที่ศาลเจ้าบนภูเขา ตอนกลางคืนเธอร้องไห้ไม่หยุด"


class LangTests(unittest.TestCase):
    def test_project_language_file(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(lang.project_language(d), "vi")
            lang.set_project_language(d, "th")
            self.assertEqual(lang.project_language(d), "th")
            self.assertEqual(json.loads((Path(d) / "project.json").read_text(encoding="utf-8")), {"language": "th"})

    def test_new_project_language(self):
        with tempfile.TemporaryDirectory() as d, patch.object(pipeline.paths, "PROJECTS", Path(d)):
            th = pipeline.new_project("หมู่บ้าน", language="th")
            vi = pipeline.new_project("Làng quê")
            self.assertEqual(pipeline.project_language(th), "th")
            self.assertEqual(pipeline.project_language(vi), "vi")
            self.assertFalse((vi.dir / "project.json").exists())        # tiếng Việt: không thêm tệp
            self.assertTrue(th.name.startswith("phim_thai"))

    def test_segments_keep_text_and_never_split_marks(self):
        segs = lang.segments(TH)
        self.assertEqual("".join(segs), TH)
        self.assertGreater(len(segs), 5)
        for s in segs:
            self.assertFalse("ั" <= s[0] <= "๎" and s[0] not in "เแโใไๆ",
                             f"mảnh bắt đầu bằng dấu: {s!r}")
        self.assertEqual(lang.join_units(lang.wrap_units(TH), TH), TH)
        self.assertEqual(lang.clusters("ที่"), ["ที่"])
        self.assertEqual(lang.segments("Xin chào bạn"), ["Xin ", "chào ", "bạn"])

    def test_name_pattern(self):
        import re
        self.assertTrue(re.search(lang.name_pattern("ลินดา"), "เขากอดลินดาไว้"))
        self.assertFalse(re.search(lang.name_pattern("An"), "Anh ấy"))


class TextRenderTests(unittest.TestCase):
    def test_thai_uses_sarabun_and_shaping(self):
        from storytoon.render import skutil
        f = skutil.font(60, "bold")
        blob, dy = skutil.make_blob("ที่นี่", f)
        self.assertIsNotNone(blob)
        self.assertLess(dy, 0)                                   # bù gốc toạ độ (đỉnh dòng) về baseline
        self.assertGreater(skutil.measure(f, "ที่นี่"), 0)
        g = skutil._thai_font(f)
        self.assertNotIn(0, g.textToGlyphs("ที่นี่"))               # Sarabun có đủ chữ Thái (không ô vuông)
        plain, dy0 = skutil.make_blob("Xin chào", f)
        self.assertEqual(dy0, 0.0)                               # tiếng Việt đi đường cũ
        self.assertEqual(skutil.measure(f, "Xin chào"), f.measureText("Xin chào"))

    def test_wrap_and_subtitle_chunks(self):
        from storytoon.render import overlays, skutil
        f = skutil.font(40, "extrabold")
        lines = skutil.wrap_text(TH, f, 500)
        self.assertGreater(len(lines), 1)
        self.assertEqual("".join(l.replace(" ", "") for l in lines), TH.replace(" ", ""))
        long_th = TH + " ตั้งแต่คืนนั้นทุกคนในหมู่บ้านต่างก็รู้ความลับ"
        chunks = overlays.split_subtitle_chunks(long_th, 1920, 1080)
        self.assertEqual("".join(c.replace(" ", "") for c in chunks), long_th.replace(" ", ""))
        self.assertGreater(len(chunks), 1)
        self.assertTrue(any(c.endswith("ภูเขา") for c in chunks), chunks)   # ưu tiên ngắt ở dấu cách
        # tiếng Việt không đổi
        self.assertEqual(skutil.wrap_text("Xin chào các bạn", f, 10000), ["Xin chào các bạn"])

    def test_srt_wrap_thai(self):
        out = timing._srt_wrap(TH, 30)
        self.assertGreater(len(out), 1)
        self.assertEqual("".join(o.replace(" ", "") for o in out), TH.replace(" ", ""))


class PacingTests(unittest.TestCase):
    def test_thai_sentence_end_from_script(self):
        script = "ฉันเดินไปที่ศาลเจ้าบนภูเขา เธอร้องไห้"
        a, b, c = Line(text="ฉันเดินไปที่"), Line(text="ศาลเจ้าบนภูเขา"), Line(text="เธอร้องไห้")
        ends = timing.sentence_ends([a, b, c], script)
        self.assertFalse(ends[id(a)])         # cắt giữa cụm viết liền -> đọc liền
        self.assertTrue(ends[id(b)])          # sau là dấu cách -> hết câu
        self.assertTrue(timing.continues(a, b, ends))
        self.assertFalse(timing.continues(b, c, ends))
        self.assertEqual(timing._join_fragments([a, b]), "ฉันเดินไปที่ศาลเจ้าบนภูเขา")
        # tiếng Việt: dấu câu như cũ
        self.assertTrue(timing.continues(Line(text="Con gái trong làng,"), Line(text="trước đêm")))

    def test_story_pauses_thai(self):
        script = "ฉันเดินไปที่ศาลเจ้าบนภูเขา เธอร้องไห้"
        sb = Storyboard(title="t", shots=[
            Shot(id="s001", location="a", lines=[Line(text="ฉันเดินไปที่", duration=1.0)]),
            Shot(id="s002", location="b", lines=[Line(text="ศาลเจ้าบนภูเขา", duration=1.0)]),
            Shot(id="s003", location="b", lines=[Line(text="เธอร้องไห้", duration=1.0)])])
        pauses, _ = timing.story_pauses(sb, script)
        self.assertEqual(pauses[1], timing.PAUSE_CONTINUE)
        self.assertGreater(pauses[2], timing.PAUSE_CONTINUE)

    def test_paragraph_words_thai(self):
        from storytoon.audio.paragraphs import line_paragraphs
        script = "ฉันเดินไปที่ศาลเจ้า\n\nเธอร้องไห้ไม่หยุดตลอดคืน"
        self.assertEqual(line_paragraphs(script, ["ฉันเดินไปที่ศาลเจ้า", "เธอร้องไห้ไม่หยุดตลอดคืน"]),
                         [(0, 0), (1, 1)])


class VoiceTests(unittest.TestCase):
    TCFG = {"engine": "capcut", "language": "vi", "narrator_voice": "BV075_streaming",
            "default_male": "BV075_streaming", "default_female": "BV075_streaming", "rate": "+20%",
            "auto_vary": False}

    def test_engine_of_and_choices(self):
        self.assertEqual(voices.engine_of("th-TH-NiwatNeural", "th"), "edge")
        cap = voices.catalog("capcut", "th")[0]["id"]
        self.assertEqual(voices.engine_of(cap, "th"), "capcut")
        groups = {c["group"] for c in voices.all_choices("th")}
        self.assertEqual(groups, {"CapCut", "Edge"})

    def test_role_settings_legacy_and_thai_defaults(self):
        vi = voices.role_settings(self.TCFG, "vi")
        self.assertEqual(vi["narrator"], "BV075_streaming")
        self.assertEqual(vi["rate"], "+20%")
        th = voices.role_settings(self.TCFG, "th")
        self.assertEqual(th["male"], "th-TH-NiwatNeural")
        self.assertEqual(voices.engine_of(th["female"], "th"), "capcut")
        mixed = {**self.TCFG, "voices": {"th": {"narrator": th["female"], "male": "th-TH-NiwatNeural",
                                                "female": th["female"], "rate": "+5%"}}}
        self.assertEqual(voices.role_settings(mixed, "th")["rate"], "+5%")

    def test_voice_map_mixes_engines(self):
        sb = Storyboard(title="t", characters=[CharacterDef(id="a", name="ชาย", gender="male"),
                                               CharacterDef(id="b", name="หญิง", gender="female")])
        vmap = timing.build_voice_map(sb, self.TCFG, language="th")
        self.assertEqual(voices.engine_of(vmap["a"].voice, "th"), "edge")
        self.assertEqual(voices.engine_of(vmap["b"].voice, "th"), "capcut")

    def test_synth_uses_engine_per_voice(self):
        calls = []

        async def fake(text, voice, out_path, *, rate=None, pitch=None, engine=None):
            calls.append((voice, engine.name))
            return 1.0
        sb = Storyboard(title="t", characters=[CharacterDef(id="a", name="ชาย", gender="male")])
        vmap = timing.build_voice_map(sb, self.TCFG, language="th")
        engines = {"capcut": SimpleNamespace(name="capcut:th:v1"), "edge": SimpleNamespace(name="edge")}
        jobs = [(Line(text="สวัสดี", speaker="a"), vmap["a"], Path("x1.wav")),
                (Line(text="ฉันเดินไป"), vmap["narrator"], Path("x2.wav"))]
        with patch.object(tts, "synth_line_async", side_effect=fake):
            tts.run_coro(timing._synth_all(jobs, None, engine_for=lambda s: engines[voices.engine_of(s.voice, "th")]))
        self.assertEqual(dict(calls), {vmap["a"].voice: "edge", vmap["narrator"].voice: "capcut:th:v1"})

    def test_voice_cast_accepts_both_engines(self):
        with tempfile.TemporaryDirectory() as d:
            voice_cast.set_voice(Path(d), "a", "th-TH-NiwatNeural", "capcut", "th")
            cap = voices.catalog("capcut", "th")[0]["id"]
            voice_cast.set_voice(Path(d), "b", cap, "edge", "th")
            self.assertEqual(voice_cast.active(Path(d), "capcut", "th"), {"a": "th-TH-NiwatNeural", "b": cap})
            with self.assertRaises(ValueError):
                voice_cast.set_voice(Path(d), "c", "vi-VN-HoaiMyNeural", "edge", "th")


class PromptAndIdTests(unittest.TestCase):
    def test_prompt_vi_unchanged_and_thai_variant(self):
        from storytoon.script import prompts
        self.assertIs(prompts.system_prompt("vi"), prompts.SYSTEM_PROMPT)
        th = prompts.system_prompt("th")
        self.assertIn("TIẾNG THÁI", th)
        self.assertIn("บทที่ N", th)
        self.assertNotIn("Convert the Vietnamese script", th)
        p = prompts.build_chunk_prompt("x", chunk_index=1, chunk_count=2, chapters_so_far=1, language="th")
        self.assertIn("บทที่ 2", p)

    def test_thai_names_do_not_merge(self):
        from storytoon.script.postprocess import _IdResolver, sb_char_by_name
        r = _IdResolver({})
        a = r.define("", "ลินดา")
        b = r.define("", "สมชาย")
        self.assertNotEqual(a, b)
        self.assertEqual(r.define("", "ลินดา"), a)
        self.assertEqual(r.resolve("สมชาย"), b)
        sb = Storyboard(title="t", characters=[CharacterDef(id="linda", name="ลินดา"),
                                               CharacterDef(id="somchai", name="สมชาย")])
        self.assertEqual(sb_char_by_name(sb, "สมชาย"), "somchai")
        self.assertEqual(r.define("chu_tu", "Chú Tư"), "chu_tu")      # tiếng Việt như cũ

    def test_thai_chunking(self):
        from storytoon.script.chunking import is_chapter_heading, split_script
        self.assertTrue(is_chapter_heading("บทที่ 2 ความลับ"))
        long = " ".join(["ฉันเดินไปที่ศาลเจ้าบนภูเขาตอนกลางคืน"] * 300)
        parts = split_script(long, target_chars=1000, max_chars=1200)
        self.assertGreater(len(parts), 3)
        self.assertTrue(all(len(p) <= 1200 for p in parts))


class VietnameseUnchangedTests(unittest.TestCase):
    def test_shot_hash_has_no_lang_key_for_vietnamese(self):
        from storytoon.render import film
        shot = Shot(id="s001", location="insert:none", lines=[Line(text="Xin chào")])
        sb = Storyboard(title="t", shots=[shot])
        with tempfile.TemporaryDirectory() as d:
            h_vi = film.shot_hash(shot, sb, Path(d), 1920, 1080, 30, 60, "libx264")
            sb.language = "th"
            h_th = film.shot_hash(shot, sb, Path(d), 1920, 1080, 30, 60, "libx264")
            sb.language = None
            self.assertEqual(film.shot_hash(shot, sb, Path(d), 1920, 1080, 30, 60, "libx264"), h_vi)
        self.assertNotEqual(h_vi, h_th)

    def test_storyboard_dump_unchanged_for_vietnamese(self):
        sb = Storyboard(title="t")
        self.assertNotIn("language", json.loads(sb.model_dump_json(exclude_none=True)))


if __name__ == "__main__":
    unittest.main()
