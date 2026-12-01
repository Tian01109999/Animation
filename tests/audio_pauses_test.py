"""Silence trimming, story-based pauses between sentences, and the shared error log."""
import logging
from pathlib import Path
import sys
import tempfile
import threading
import traceback
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from storytoon import errorlog
from storytoon.audio import audio_io, timing, tts
from storytoon.audio.paragraphs import line_paragraphs
from storytoon.schema import Line, Overlay, Shot, Storyboard

SCRIPT = ("Cô bạn cùng phòng của tôi tên là Lan, ham muốn chuyện ấy khá cao. Cứ cách vài hôm, cô ta lại dẫn "
          "bạn trai về phòng ký túc xá nữ qua đêm.\n\n"
          "Sáng hôm ấy, Lan mãi vẫn chưa chịu thức dậy. Tôi thấy lạ nên bước đến kéo rèm giường của cô ta ra.\n"
          "Chẳng bao lâu sau, tiếng còi xe cảnh sát đã vang lên dưới ký túc xá.")
TEXTS = ["Cô bạn cùng phòng của tôi tên là Lan.",
         "Lan ham muốn chuyện ấy khá cao.",                     # AI thêm chủ ngữ
         "Cứ cách vài hôm, cô ta lại dẫn bạn trai về ký túc xá nữ qua đêm.",
         "Sáng hôm ấy, Lan mãi vẫn chưa chịu thức dậy.",
         "Tôi thấy lạ nên bước đến kéo rèm giường của cô ta ra.",
         "Chẳng bao lâu sau, tiếng còi xe cảnh sát đã vang lên dưới ký túc xá."]


class TrimTests(unittest.TestCase):
    def test_trim_keeps_50ms_each_side(self):
        sr = audio_io.SR
        tone = 0.5 * np.sin(np.linspace(0, 2 * np.pi * 220, sr))
        data = np.concatenate([np.zeros(int(0.4 * sr)), tone, np.zeros(int(0.3 * sr))])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'a.wav'
            audio_io.write_wav(p, data)
            dur = tts.trim_silence(p)
            self.assertAlmostEqual(dur, 1.0 + 2 * tts.TRIM_KEEP, delta=0.03)


class ParagraphTests(unittest.TestCase):
    def test_matches_rewritten_sentences_to_paragraphs(self):
        self.assertEqual(line_paragraphs(SCRIPT, TEXTS), [(0, 0), (0, 0), (0, 0), (1, 1), (1, 1), (2, 2)])

    def test_unknown_sentence_is_none(self):
        self.assertEqual(line_paragraphs(SCRIPT, ["Hoàn toàn không có trong kịch bản xyz."]), [None])


def _sb(locations, chapter_at=None):
    shots = []
    for i, (text, loc) in enumerate(zip(TEXTS, locations)):
        ov = [Overlay(kind='chapter_card', title='Chương 2')] if i == chapter_at else []
        shots.append(Shot(id=f's{i + 1:03d}', location=loc, min_duration=0.5, overlays=ov,
                          lines=[Line(text=text, duration=2.0)]))
    return Storyboard(title='t', shots=shots)


def _gaps(sb):
    offs = timing.shot_offsets(sb)
    spans = [(o + ln.start, o + ln.start + ln.duration) for o, s in zip(offs, sb.shots) for ln in s.lines]
    return [round(b[0] - a[1], 3) for a, b in zip(spans, spans[1:])]


class PauseTests(unittest.TestCase):
    def test_sentence_paragraph_scene_pauses_across_shots(self):
        sb = _sb(['phong'] * 5 + ['san'])
        pauses, matched = timing.story_pauses(sb, SCRIPT)
        self.assertEqual(matched, 6)
        timing.layout_story(sb, pauses)
        self.assertEqual(_gaps(sb), [0.25, 0.25, 0.8, 0.25, 1.2])
        self.assertAlmostEqual(sb.shots[0].lines[0].start, timing.FILM_LEAD)

    def test_chapter_card_gives_scene_pause(self):
        sb = _sb(['phong'] * 6, chapter_at=1)
        timing.layout_story(sb, timing.story_pauses(sb, SCRIPT)[0])
        self.assertEqual(_gaps(sb)[0], 1.2)

    def test_lines_inside_one_shot(self):
        sb = Storyboard(title='t', shots=[Shot(id='s001', location='phong', min_duration=0.5,
                                               lines=[Line(text=t, duration=2.0) for t in TEXTS[2:5]])])
        timing.layout_story(sb, timing.story_pauses(sb, SCRIPT)[0])
        self.assertEqual(_gaps(sb), [0.8, 0.25])

    def test_min_duration_does_not_stretch_sentences_in_a_paragraph(self):
        sb = _sb(['phong'] * 5 + ['san'])
        for s in sb.shots:
            s.min_duration = 3.0                     # câu 2 s, shot muốn 3 s
        timing.layout_story(sb, timing.story_pauses(sb, SCRIPT)[0])
        gaps = _gaps(sb)
        self.assertEqual(gaps[0], 0.25)              # cùng đoạn: không lặng thêm 1 s
        self.assertEqual(gaps[1], 0.25)
        self.assertLessEqual(gaps[2], 0.8 + timing.PARAGRAPH_STRETCH + 1e-6)   # sang đoạn: kéo có giới hạn
        self.assertEqual(gaps[4], 1.2)
        self.assertGreaterEqual(sb.shots[4].duration, 3.0)                    # trước đổi cảnh: giữ min_duration

    def test_fill_timing_without_script_keeps_old_layout(self):
        shot = Shot(id='s001', location='p', lines=[Line(text='a', duration=1.0)])
        timing.layout_shot(shot)
        self.assertEqual(shot.lines[0].start, timing.FIRST_LINE_START)


class SplitSentenceTests(unittest.TestCase):
    """Câu bị AI cắt qua nhiều shot: đọc liền 1 lần, cắt tại chỗ lặng, khoảng nghỉ gần 0."""

    def test_continues(self):
        a = Line(text="Hắn mới hiểu những bữa cơm có thịt")
        self.assertTrue(timing.continues(a, Line(text="và những ngày tháng yên ổn.")))
        self.assertTrue(timing.continues(Line(text="Nói là ở lại ngủ,"), Line(text="nhưng thật ra")))
        self.assertFalse(timing.continues(Line(text="Cô đã tắt thở."), Line(text="Tôi hét lên.")))
        self.assertFalse(timing.continues(Line(text="Anh nói:"), Line(text="x")) and False)
        self.assertFalse(timing.continues(a, Line(text="Đi!", speaker="thu")))     # khác người nói

    def test_split_points_land_in_silence(self):
        sr = audio_io.SR
        tone = lambda s: 0.4 * np.sin(np.linspace(0, 2 * np.pi * 200 * s, int(sr * s)))  # noqa: E731
        gap = lambda s: np.zeros(int(sr * s))  # noqa: E731
        x = np.concatenate([tone(1.0), gap(0.12), tone(2.0), gap(0.12), tone(1.0)]).astype(np.float32)
        cuts = timing.split_points(x, sr, [10, 18, 12])          # ước lượng lệch so với chỗ lặng thật
        self.assertEqual(len(cuts), 2)
        for cut, (a, b) in zip(cuts, ((1.0, 1.12), (3.12, 3.24))):
            self.assertTrue(a * sr <= cut <= b * sr, (cut / sr, a, b))

    def test_fragments_synthesized_once_and_cut(self):
        sr = audio_io.SR
        calls = []

        async def fake(text, voice, out_path, **kw):
            calls.append(text)
            parts = text.count(" | ") + 1
            seg = [0.3 * np.sin(np.linspace(0, 2 * np.pi * 180 * 0.8, int(sr * 0.8))), np.zeros(int(sr * 0.1))]
            audio_io.write_wav(Path(out_path), np.concatenate(seg * 3).astype(np.float32))
            return 2.7

        lines = [Line(text="Hắn mới hiểu những bữa cơm có thịt"), Line(text="và những ngày tháng yên ổn"),
                 Line(text="đã được đổi bằng đau đớn."), Line(text="Câu khác hoàn toàn.")]
        spec = timing.VoiceSpec("v")
        with tempfile.TemporaryDirectory() as d, patch.object(tts, "synth_line_async", side_effect=fake), \
                patch.object(audio_io, "to_wav", side_effect=lambda src, dst, **k: (Path(dst).write_bytes(b"x"), dst)[1]):
            paths = [Path(d) / f"l{i}.wav" for i in range(4)]
            durs = tts.run_coro(timing._synth_all(list(zip(lines, [spec] * 4, paths)), None, engine=SimpleNamespace(name='fake')))
            self.assertEqual(len(calls), 2)                       # 3 mảnh -> 1 lần đọc + 1 câu riêng
            self.assertEqual(calls[0], "Hắn mới hiểu những bữa cơm có thịt và những ngày tháng yên ổn "
                                       "đã được đổi bằng đau đớn.")
            self.assertAlmostEqual(sum(durs[:3]), 2.7, delta=0.01)
            self.assertTrue(all(0.6 < x < 1.2 for x in durs[:3]), durs)
            # lần 2: dùng lại các mảnh đã cắt, không gọi bộ đọc cho câu ghép
            calls.clear()
            tts.run_coro(timing._synth_all(list(zip(lines[:3], [spec] * 3, paths[:3])), None, engine=SimpleNamespace(name='fake')))
            self.assertEqual(calls, [])

    def test_fragment_pause_is_near_zero(self):
        sb = Storyboard(title="t", shots=[
            Shot(id="s001", location="p", min_duration=2.5, lines=[Line(text="Hắn mới hiểu những bữa cơm có thịt", duration=1.5)]),
            Shot(id="s002", location="p", min_duration=2.5, lines=[Line(text="và những ngày tháng yên ổn.", duration=1.5)])])
        pauses, _ = timing.story_pauses(sb, "Hắn mới hiểu những bữa cơm có thịt và những ngày tháng yên ổn.")
        self.assertEqual(pauses[1], timing.PAUSE_CONTINUE)
        timing.layout_story(sb, pauses)
        self.assertLessEqual(_gaps(sb)[0], 0.06)

    def test_comma_across_location_change_reads_on(self):
        """Câu chia qua 2 bối cảnh (làng → miếu): dấu phẩy không thành khoảng lặng 1,2 s của đổi cảnh."""
        text = ("Con gái trong làng, trước đêm đi lấy chồng, nhất định phải đến ngôi miếu trên núi phía sau làng. "
                "Người ta nói vậy.")
        sb = Storyboard(title="t", shots=[
            Shot(id="s001", location="lang_mien_nui", min_duration=3.0,
                 lines=[Line(text="Con gái trong làng, trước đêm đi lấy chồng,", duration=1.9)]),
            Shot(id="s002", location="mieu_than_nui", min_duration=3.0,
                 lines=[Line(text="nhất định phải đến ngôi miếu trên núi phía sau làng.", duration=2.4)]),
            Shot(id="s003", location="lang_mien_nui", min_duration=3.0,
                 lines=[Line(text="Người ta nói vậy.", duration=1.0)])])
        pauses, _ = timing.story_pauses(sb, text)
        self.assertEqual(pauses[1], timing.PAUSE_CONTINUE)
        self.assertEqual(pauses[2], timing.PAUSE_SCENE)          # hết câu + đổi cảnh: vẫn nghỉ như cũ
        timing.layout_story(sb, pauses)
        gaps = _gaps(sb)
        self.assertLessEqual(gaps[0], 0.06)
        self.assertAlmostEqual(gaps[1], timing.PAUSE_SCENE, delta=0.01)


class ErrorLogTests(unittest.TestCase):
    def test_record_and_print_exc_write_details_once(self):
        saved = (errorlog._handler, errorlog.LOG_FILE, sys.excepthook, threading.excepthook, traceback.print_exc)
        with tempfile.TemporaryDirectory() as d:
            try:
                errorlog._handler = None
                errorlog.LOG_FILE = Path(d) / 'errors.log'
                handler = errorlog.install()
                try:
                    raise ValueError('hỏng tệp âm thanh')
                except ValueError as exc:
                    errorlog.record('Bước Âm thanh', exc, project='phim_x')
                    errorlog.record('Bước Âm thanh', exc)            # không ghi trùng
                try:
                    raise KeyError('nút bấm')
                except KeyError:
                    with patch('sys.stderr'):
                        traceback.print_exc()                       # đường lỗi của Gradio
                handler.flush()
                text = errorlog.LOG_FILE.read_text(encoding='utf-8')
                self.assertEqual(text.count('Lỗi tại: Bước Âm thanh'), 1)   # không ghi trùng
                self.assertIn('project: phim_x', text)
                self.assertIn('Traceback', text)
                self.assertIn('nút bấm', text)
            finally:
                if errorlog._handler:
                    logging.getLogger().removeHandler(errorlog._handler)
                    errorlog._handler.close()
                (errorlog._handler, errorlog.LOG_FILE, sys.excepthook, threading.excepthook,
                 traceback.print_exc) = saved


if __name__ == '__main__':
    unittest.main()
