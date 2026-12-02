"""Bước audio của pipeline: TTS mọi câu thoại -> điền Line.audio/start/duration/visemes, Shot.duration,
và ghi projects/<p>/subtitles.srt.

    fill_timing(storyboard, project_dir, cfg=None, *, progress=None, lipsync=True) -> Storyboard
    shot_offsets(storyboard) -> list[float]      # thời điểm bắt đầu tuyệt đối của từng shot
    film_duration(storyboard) -> float
"""
from __future__ import annotations

import asyncio
import json
import logging
import re
import textwrap
import zlib
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..schema import CharacterDef, Line, Shot, Storyboard
from . import audio_io
from . import lipsync as _lip
from . import tts
from . import voices

log = logging.getLogger(__name__)

FIRST_LINE_START = 0.25   # giây, câu đầu tiên trong shot (bố cục cũ, dùng khi không có kịch bản)
LINE_GAP = 0.15           # nghỉ giữa các câu trong shot
TAIL = 0.45               # đuôi sau câu cuối

# Nghỉ theo nội dung câu chuyện (không theo ranh giới shot)
PAUSE_SENTENCE = 0.25     # câu nối tiếp trong cùng đoạn văn (+ ~0.1 s lặng giữ ở 2 đầu file giọng)
PARAGRAPH_STRETCH = 0.5   # sang đoạn mới: shot được kéo cho đủ min_duration nhưng lặng thêm tối đa chừng này
PAUSE_PARAGRAPH = 0.8     # sang đoạn văn mới
PAUSE_SCENE = 1.2         # đổi bối cảnh hoặc có thẻ chương
SHOT_LEAD = 0.15          # phần khoảng nghỉ nằm ở đầu shot mới (hình đổi trước tiếng một chút)
FILM_LEAD = 0.25          # lặng trước câu đầu tiên của phim
FILM_TAIL = 0.8           # lặng sau câu cuối cùng của phim
TAIL_BEFORE_SILENT = 0.3  # đuôi khi shot kế tiếp không có lời (shot đó tự tạo khoảng nghỉ)
MIN_SHOT = 0.5            # thời lượng tối thiểu của 1 shot (giây)
TTS_CONCURRENCY = 4
LIPSYNC_WORKERS = 4

Progress = Callable[[str, float], None]

# điều chỉnh giọng theo độ tuổi (edge-tts chỉ có 2 giọng tiếng Việt -> phân biệt bằng pitch/rate)
_AGE_TUNING: dict[str, tuple[int, int]] = {   # (Δrate %, Δpitch Hz)
    "child": (8, 30), "young": (4, 8), "adult": (0, 0), "old": (-10, -10),
}
_SAME_VOICE_PITCH_STEPS = (0, -6, 6, -12, 12, -18, 18)


@dataclass(frozen=True)
class VoiceSpec:
    voice: str
    rate: str = "+0%"
    pitch: str = "+0Hz"


def _parse_pct(rate: str) -> int:
    m = re.fullmatch(r"\s*([+-]?\d+)\s*%\s*", rate or "")
    return int(m.group(1)) if m else 0


def _fmt(v: int, unit: str) -> str:
    return f"{v:+d}{unit}"


def _tts_cfg(cfg: dict[str, Any] | None) -> dict[str, Any]:
    if cfg is None:
        from ..config import cfg as load_cfg
        cfg = load_cfg()
    return dict(cfg.get("tts") or {})


def build_voice_map(sb: Storyboard, tcfg: dict[str, Any], overrides: dict[str, str] | None = None,
                    language: str | None = None) -> dict[str, VoiceSpec]:
    """speaker id -> VoiceSpec. Mặc định dùng ĐÚNG giọng + tốc độ trong cài đặt (người kể / nam / nữ), không tự biến
    đổi. Chỉ khi tts.auto_vary = true mới lệch pitch/rate theo tuổi và khi trùng giọng — với CapCut việc lệch pitch
    làm bằng resample nên nghe như giọng khác / méo, vì vậy tắt mặc định.
    `language`: ngôn ngữ project (None = tts.language). Mỗi vai lấy giọng từ cài đặt của ngôn ngữ đó
    (voices.role_settings) — giọng có thể thuộc CapCut hoặc Edge.
    `overrides` (giọng chọn riêng trong tab Kho assets, đã lọc hợp lệ): nhân vật đó đọc đúng giọng đã chọn,
    tốc độ chung, không lệch cao độ."""
    roles = voices.role_settings(tcfg, language)
    out = _build_voice_map_auto(sb, tcfg, roles)
    if overrides:
        rate = _fmt(_parse_pct(roles["rate"]), "%")
        for c in sb.characters:
            if overrides.get(c.id):
                out[c.id] = VoiceSpec(overrides[c.id], rate, "+0Hz")
    return out


def _build_voice_map_auto(sb: Storyboard, tcfg: dict[str, Any], roles: dict[str, str]) -> dict[str, VoiceSpec]:
    if not tcfg.get('auto_vary', True):
        base_rate = _parse_pct(roles["rate"])
        language = roles["language"]
        narrator = roles["narrator"]
        defaults = {"male": roles["male"], "female": roles["female"]}
        rate = _fmt(base_rate, "%")
        out = {"narrator": VoiceSpec(narrator, rate, "+0Hz")}
        for c in sb.characters:
            explicit = bool(tcfg.get('use_character_voices')) and voices.valid_any(c.voice, language)
            out[c.id] = VoiceSpec(c.voice if explicit else defaults.get(c.gender, narrator), rate, "+0Hz")
        return out
    return _build_voice_map_varied(sb, tcfg, roles)


def _build_voice_map_varied(sb: Storyboard, tcfg: dict[str, Any], roles: dict[str, str]) -> dict[str, VoiceSpec]:
    """(tts.auto_vary) Nhân vật trùng giọng gốc + cùng tuổi được lệch pitch để dễ phân biệt."""
    base_rate = _parse_pct(roles["rate"])
    language = roles["language"]
    narrator = roles["narrator"]
    defaults = {"male": roles["male"], "female": roles["female"]}
    out = {"narrator": VoiceSpec(narrator, _fmt(base_rate, "%"), "+0Hz")}
    used: dict[tuple[str, int, int], int] = {}
    for c in sb.characters:
        # Generated storyboards may still carry old Edge IDs. Settings are authoritative;
        # explicit character overrides are opt-in and must match the language.
        explicit = bool(tcfg.get('use_character_voices')) and voices.valid_any(c.voice, language)
        voice = c.voice if explicit else defaults.get(c.gender, narrator)
        d_rate, d_pitch = _AGE_TUNING.get(c.age, (0, 0))
        if not explicit:
            k = (voice, d_rate, d_pitch)
            idx = used.get(k, 0)
            used[k] = idx + 1
            # người dẫn chuyện chiếm vị trí 0 của giọng narrator ở tuổi adult
            if voice == narrator and d_pitch == 0:
                idx += 1
            d_pitch += _SAME_VOICE_PITCH_STEPS[idx % len(_SAME_VOICE_PITCH_STEPS)]
        out[c.id] = VoiceSpec(voice, _fmt(base_rate + d_rate, "%"), _fmt(d_pitch, "Hz"))
    return out


def _voice_for(speaker: str, vmap: dict[str, VoiceSpec]) -> VoiceSpec:
    if speaker not in vmap:
        log.warning("Không có nhân vật '%s' trong storyboard — dùng giọng người dẫn chuyện.", speaker)
    return vmap.get(speaker, vmap["narrator"])


def _audio_name(shot: Shot, idx: int, line: Line, spec: VoiceSpec, engine_name: str = 'edge') -> str:
    key = tts.cache_key(line.text, spec.voice, spec.rate, spec.pitch, engine_name)
    return f"{shot.id}_{idx:02d}_{key[:10]}.wav"


# ---------------------------------------------------------------- câu bị cắt ngang qua nhiều shot
# AI tách câu dài thành nhiều shot ("…những bữa cơm có thịt" / "và những ngày tháng…" / "sự đau đớn…"). Đọc riêng
# từng mảnh làm giọng hạ xuống kết câu giữa chừng rồi bắt đầu lại — nghe như lạc giọng. Các mảnh liền nhau của cùng
# người nói được ĐỌC MỘT LẦN thành câu trọn vẹn, rồi cắt âm thanh ra cho từng shot tại chỗ lặng giữa hai từ.
_SENTENCE_END = re.compile(r"[.!?…]+[\"”»’')\]]*\s*$")
GROUP_MAX_LINES = 5
GROUP_MAX_CHARS = 320
PAUSE_CONTINUE = 0.05      # nghỉ giữa 2 mảnh của cùng một câu (đã có khoảng ngắt tự nhiên trong âm cắt ra)
SPLIT_SEARCH = 0.35        # tìm điểm cắt trong ±0.35 s quanh vị trí ước lượng theo số ký tự
SPLIT_VERSION = 1


def continues(prev: Line, line: Line, ends: dict[int, bool] | None = None) -> bool:
    """`line` là phần tiếp theo của cùng một câu với `prev` (cùng người nói, `prev` chưa kết câu).

    `ends` (tiếng Thái — không dùng dấu chấm cuối câu): {id(câu): đã hết câu?} tính từ kịch bản gốc bằng
    `sentence_ends`; câu không có trong bảng dùng dấu .!?… như tiếng Việt."""
    if prev.speaker != line.speaker:
        return False
    if ends is not None and id(prev) in ends:
        return not ends[id(prev)]
    return not _SENTENCE_END.search(tts.normalize_text(prev.text))


def sentence_ends(lines: list[Line], script_text: str | None) -> dict[int, bool]:
    """Tiếng Thái: câu đã hết hay còn tiếp — tra vị trí từng câu (theo thứ tự) trong kịch bản gốc. Ngay sau câu là
    dấu cách / xuống dòng / hết kịch bản -> hết câu (người Thái ngắt câu bằng khoảng trắng); ngay sau là chữ ->
    câu bị AI cắt giữa chừng, đọc liền với mảnh sau. Câu không tìm thấy -> coi như hết câu (an toàn: có nghỉ)."""
    from .. import lang
    script = tts.normalize_text(script_text or "")
    out: dict[int, bool] = {}
    pos = 0
    for ln in lines:
        t = tts.normalize_text(ln.text)
        if not t or not lang.is_thai(t):
            continue
        i = script.find(t, pos)
        if i < 0:
            i = script.find(t)
        if i < 0:
            out[id(ln)] = True
            continue
        end = i + len(t)
        nxt = script[end:end + 1]
        out[id(ln)] = (not nxt) or nxt.isspace() or bool(_SENTENCE_END.search(t))
        pos = end
    return out


def _letters(text: str) -> int:
    # dấu Thái (nguyên âm trên/dưới, dấu thanh) không phải isalnum -> đếm thêm để chia âm thanh theo độ dài thật
    return max(1, sum(ch.isalnum() or "ั" <= ch <= "๎" for ch in text))


def split_points(x, sr: int, weights: list[int], search: float = SPLIT_SEARCH) -> list[int]:
    """Chỉ số mẫu để cắt `x` thành len(weights) phần: ước lượng theo tỉ lệ ký tự rồi dời tới khung 20 ms yên nhất."""
    import numpy as np
    mono = np.abs(x if x.ndim == 1 else x.mean(axis=1))
    hop = int(sr * 0.02)
    n = max(1, len(mono) // hop)
    energy = np.sqrt((mono[: n * hop].reshape(n, hop) ** 2).mean(axis=1)) if n else np.zeros(1)
    total = float(sum(weights))
    cuts, acc, prev = [], 0.0, 0
    for w in weights[:-1]:
        acc += w
        est = int(len(mono) * acc / total) // hop
        lo = max(prev // hop + 5, est - int(search * sr / hop))
        hi = min(n - 5, est + int(search * sr / hop))
        k = est if hi <= lo else lo + int(np.argmin(energy[lo:hi]))
        cut = max(prev + hop, min(len(mono) - hop, k * hop + hop // 2))
        cuts.append(cut)
        prev = cut
    return cuts


def _write_piece(data, path: Path, key: str) -> float:
    import json as _json

    import numpy as np
    fade = min(len(data) // 4, int(audio_io.SR * 0.006))
    if fade > 1:
        data = data.copy()
        ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        data[:fade] *= ramp if data.ndim == 1 else ramp[:, None]
        data[-fade:] *= ramp[::-1] if data.ndim == 1 else ramp[::-1, None]
    audio_io.write_wav(path, data, audio_io.SR)
    audio_io.to_wav(path, tts.wav16_path(path), sr=16000, channels=1)
    duration = len(data) / audio_io.SR
    path.with_suffix(".json").write_text(_json.dumps({"key": key, "duration": duration, "trim": tts.TRIM_VERSION,
                                                      "split": SPLIT_VERSION}, ensure_ascii=False), encoding="utf-8")
    return duration


def _piece_cached(path: Path, key: str) -> float | None:
    import json as _json
    meta = path.with_suffix(".json")
    try:
        data = _json.loads(meta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if data.get("key") != key or not path.exists() or not tts.wav16_path(path).exists():
        return None
    return float(data.get("duration") or 0.0) or None


def _group_jobs(jobs: list[tuple[Line, "VoiceSpec", Path]], ends: dict[int, bool] | None = None
                ) -> list[list[int]]:
    groups: list[list[int]] = []
    for k, (ln, spec, _p) in enumerate(jobs):
        if groups:
            g = groups[-1]
            pl, ps, _ = jobs[g[-1]]
            chars = sum(len(jobs[i][0].text) for i in g) + len(ln.text)
            if ps == spec and continues(pl, ln, ends) and len(g) < GROUP_MAX_LINES and chars <= GROUP_MAX_CHARS:
                g.append(k)
                continue
        groups.append([k])
    return groups


def _join_fragments(lines: list[Line]) -> str:
    """Ghép các mảnh của một câu: tiếng Việt nối bằng dấu cách; tiếng Thái viết liền (mảnh bị cắt giữa cụm chữ
    không có dấu cách trong kịch bản gốc)."""
    parts = [tts.normalize_text(ln.text) for ln in lines]
    if any("฀" <= ch <= "๿" for p in parts for ch in p):
        return "".join(parts)
    return " ".join(parts)


async def _synth_group(lines: list[Line], spec: "VoiceSpec", paths: list[Path], audio_dir: Path,
                       engine: tts.TTSEngine) -> list[float]:
    """Đọc cả câu một lần rồi cắt thành các mảnh (có cache theo nội dung cả câu)."""
    joined = _join_fragments(lines)
    gkey = tts.cache_key(joined, spec.voice, spec.rate, spec.pitch, engine.name)
    keys = [f"{gkey}#{i}/{len(lines)}/s{SPLIT_VERSION}" for i in range(len(lines))]
    cached = [_piece_cached(p, k) for p, k in zip(paths, keys)]
    if all(c is not None for c in cached):
        return [float(c) for c in cached]
    whole = audio_dir / f"sent_{gkey[:16]}.wav"
    await tts.synth_line_async(joined, spec.voice, whole, rate=spec.rate, pitch=spec.pitch, engine=engine)

    def cut() -> list[float]:
        x, sr = audio_io.read_wav(whole)
        cuts = [0, *split_points(x, sr, [_letters(ln.text) for ln in lines]), len(x)]
        return [_write_piece(x[a:b], p, k) for a, b, p, k in zip(cuts, cuts[1:], paths, keys)]
    return await asyncio.to_thread(cut)


# ---------------------------------------------------------------- TTS song song
async def _synth_all(jobs: list[tuple[Line, VoiceSpec, Path]], progress: Progress | None,
                     engine: tts.TTSEngine | None = None, *,
                     engine_for: Callable[[VoiceSpec], tts.TTSEngine] | None = None,
                     ends: dict[int, bool] | None = None) -> list[float]:
    """`engine`: ép một bộ đọc cho mọi câu; `engine_for(spec)`: bộ đọc theo từng giọng (giọng trộn CapCut + Edge)."""
    sem = asyncio.Semaphore(TTS_CONCURRENCY)
    if engine is None and engine_for is None:
        engine = tts.get_engine()

    def eng(spec: VoiceSpec) -> tts.TTSEngine:
        return engine if engine is not None else engine_for(spec)
    done = 0

    async def one(line: Line, spec: VoiceSpec, path: Path) -> float:
        nonlocal done
        async with sem:
            d = await tts.synth_line_async(line.text, spec.voice, path, rate=spec.rate, pitch=spec.pitch,
                                           engine=eng(spec))
        done += 1
        if progress:
            progress(f"Lồng tiếng {done}/{len(jobs)}", done / max(1, len(jobs)))
        return d

    groups = _group_jobs(jobs, ends)
    out: list[float] = [0.0] * len(jobs)

    async def run(g: list[int]) -> None:
        nonlocal done
        if len(g) == 1:
            out[g[0]] = await one(*jobs[g[0]])
            return
        async with sem:
            ds = await _synth_group([jobs[i][0] for i in g], jobs[g[0]][1], [jobs[i][2] for i in g],
                                    jobs[g[0]][2].parent, eng(jobs[g[0]][1]))
        for i, d in zip(g, ds):
            out[i] = d
        done += len(g)
        if progress:
            progress(f"Lồng tiếng {done}/{len(jobs)}", done / max(1, len(jobs)))

    await asyncio.gather(*(run(g) for g in groups))
    return out


# ---------------------------------------------------------------- lip sync (có cache)
def _visemes_cached(wav: Path, text: str, cache_dir: Path, use_rhubarb: bool) -> list[tuple[float, str]]:
    cache = cache_dir / (wav.stem + ".json")
    if use_rhubarb and cache.exists():
        try:
            data = json.loads(cache.read_text(encoding="utf-8"))
            # khẩu hình tính trên wav chưa cắt lặng sẽ lệch thời điểm → tính lại
            if data.get("source") == "rhubarb" and data.get("trim") == tts.TRIM_VERSION:
                return [(float(t), str(s)) for t, s in data["visemes"]]
        except (OSError, ValueError, KeyError):
            pass
    vis: list[tuple[float, str]] | None = None
    if use_rhubarb:
        try:
            vis = _lip.run_rhubarb(tts.wav16_path(wav) if tts.wav16_path(wav).exists() else wav)
        except Exception as e:
            log.warning("Rhubarb lỗi cho %s (%s) — dùng biên độ.", wav.name, e)
    if vis:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"source": "rhubarb", "visemes": vis, "trim": tts.TRIM_VERSION}),
                         encoding="utf-8")
        return vis
    return _lip.amplitude_visemes(wav)


# ---------------------------------------------------------------- tổng hợp
def shot_offsets(sb: Storyboard) -> list[float]:
    offs, t = [], 0.0
    for s in sb.shots:
        offs.append(round(t, 3))
        t += s.duration if s.duration is not None else s.min_duration
    return offs


def film_duration(sb: Storyboard) -> float:
    return round(sum(s.duration if s.duration is not None else s.min_duration for s in sb.shots), 3)


def layout_shot(shot: Shot) -> None:
    """Xếp các câu nối tiếp trong shot và tính Shot.duration (cần Line.duration đã có)."""
    t = FIRST_LINE_START
    end = 0.0
    for ln in shot.lines:
        ln.start = round(t, 3)
        end = t + (ln.duration or 0.0)
        t = end + LINE_GAP
    # sàn MIN_SHOT: min_duration 0/âm (sửa tay) làm shot 0 s -> renderer vẫn phải ra >= 1 frame -> lệch tiếng/hình
    shot.duration = round(max(shot.min_duration, end + TAIL if shot.lines else 0.0, MIN_SHOT), 3)


def _is_scene_break(prev: Shot, shot: Shot, between: list[Shot]) -> bool:
    if shot.location != prev.location:
        return True
    return any(o.kind == "chapter_card" for s in [*between, shot] for o in s.overlays)


def story_pauses(sb: Storyboard, script_text: str | None) -> tuple[list[float], int]:
    """Khoảng nghỉ trước từng câu (thứ tự phim) và số câu đối chiếu được với kịch bản."""
    from .. import lang
    from .paragraphs import line_paragraphs

    order = [(si, ln) for si, s in enumerate(sb.shots) for ln in s.lines]
    paras = line_paragraphs(script_text or "", [ln.text for _, ln in order])
    # tiếng Thái không dùng dấu chấm cuối câu: hết câu / còn tiếp tra theo kịch bản gốc
    ends = sentence_ends([ln for _, ln in order], script_text) if lang.is_thai(script_text) else None
    pauses: list[float] = []
    for k, (si, _ln) in enumerate(order):
        if k == 0:
            pauses.append(FILM_LEAD)
            continue
        pi = order[k - 1][0]
        if continues(order[k - 1][1], order[k][1], ends):
            # mảnh tiếp theo của cùng một câu: đọc liền — kể cả khi hình chuyển bối cảnh giữa câu
            # (vd "Con gái trong làng, trước đêm đi lấy chồng," [làng] → "nhất định phải đến ngôi miếu…" [miếu])
            pauses.append(PAUSE_CONTINUE)
            continue
        if si != pi and _is_scene_break(sb.shots[pi], sb.shots[si], sb.shots[pi + 1:si]):
            pauses.append(PAUSE_SCENE)
            continue
        a, b = paras[k - 1], paras[k]
        pauses.append(PAUSE_PARAGRAPH if a and b and b[0] != a[1] else PAUSE_SENTENCE)
    return pauses, sum(1 for p in paras if p)


def layout_story(sb: Storyboard, pauses: list[float]) -> None:
    """Xếp câu theo khoảng nghỉ câu chuyện; mỗi khoảng nghỉ giữa 2 shot chia thành đuôi shot trước
    + SHOT_LEAD đầu shot sau. Shot không lời giữ min_duration như cũ."""
    k = 0
    starts: dict[int, int] = {}          # shot index -> chỉ số câu đầu tiên (thứ tự phim)
    for si, s in enumerate(sb.shots):
        if s.lines:
            starts[si] = k
            k += len(s.lines)

    def lead(si: int) -> float:
        first = starts[si]
        if first == 0:
            return pauses[0]
        if si > 0 and not sb.shots[si - 1].lines:   # sau shot không lời: khoảng nghỉ đã có sẵn
            return SHOT_LEAD
        return min(SHOT_LEAD, pauses[first])

    for si, shot in enumerate(sb.shots):
        if not shot.lines:
            shot.duration = round(max(shot.min_duration, MIN_SHOT), 3)
            continue
        k = starts[si]
        t = lead(si)
        end = t
        for j, ln in enumerate(shot.lines):
            if j:
                t = end + pauses[k + j]
            ln.start = round(t, 3)
            end = t + (ln.duration or 0.0)
        nxt = pauses[starts[si + 1]] if si + 1 < len(sb.shots) and sb.shots[si + 1].lines else None
        if si + 1 >= len(sb.shots):
            tail = FILM_TAIL
        elif nxt is not None:
            tail = max(0.0, nxt - lead(si + 1))
        else:
            tail = TAIL_BEFORE_SILENT
        natural = end + tail
        if nxt is not None and nxt <= PAUSE_SENTENCE:
            # câu kế tiếp cùng đoạn văn: lời kể chảy liền, hình đổi theo lời — không kéo shot thành khoảng lặng
            floor = MIN_SHOT
        elif nxt is not None and nxt <= PAUSE_PARAGRAPH:
            floor = min(shot.min_duration, natural + PARAGRAPH_STRETCH)
        else:
            floor = shot.min_duration            # đổi cảnh / chương / shot không lời / cuối phim: giữ như cũ
        shot.duration = round(max(floor, natural, MIN_SHOT), 3)


def _srt_time(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(sb: Storyboard, out: Path, *, width: int = 45) -> Path:
    blocks: list[str] = []
    for off, shot in zip(shot_offsets(sb), sb.shots):
        for ln in shot.lines:
            if ln.start is None or ln.duration is None:
                continue
            a = off + ln.start
            text = "\n".join(_srt_wrap(tts.normalize_text(ln.text), width)) or " "
            blocks.append(f"{len(blocks) + 1}\n{_srt_time(a)} --> {_srt_time(a + ln.duration)}\n{text}\n")
    out.write_text("\n".join(blocks), encoding="utf-8")
    return out


def _srt_wrap(text: str, width: int) -> list[str]:
    """Tiếng Việt: textwrap như cũ. Tiếng Thái (viết liền): ngắt giữa các từ do ICU tách, không cắt giữa cụm chữ."""
    from .. import lang
    if not lang.is_thai(text):
        return textwrap.wrap(text, width)
    lines: list[list[str]] = []
    cur: list[str] = []
    units = lang.wrap_units(text)
    for u in units:
        if cur and len(lang.join_units(cur + [u], text)) > width:
            lines.append(cur)
            cur = [u]
        else:
            cur.append(u)
    if cur:
        lines.append(cur)
    return [lang.join_units(ln, text) for ln in lines]


def fill_timing(storyboard: Storyboard, project_dir: Path, cfg: dict[str, Any] | None = None, *,
                progress: Progress | None = None, lipsync: bool = True,
                script_text: str | None = None, language: str | None = None) -> Storyboard:
    """Điền thời gian/âm thanh/viseme cho storyboard (sửa tại chỗ và trả về chính nó).

    Có `script_text` → khoảng nghỉ theo câu chuyện (câu / đoạn văn / đổi cảnh); không có → bố cục cũ.
    `language`: ngôn ngữ project (None = tts.language) — chọn bộ giọng của ngôn ngữ đó; mỗi giọng đọc bằng đúng
    bộ đọc của nó (CapCut hoặc Edge).
    """
    from .. import lang as _lang
    project_dir = Path(project_dir)
    audio_dir = project_dir / "audio"
    lip_dir = project_dir / "lipsync"
    audio_dir.mkdir(parents=True, exist_ok=True)
    tcfg = _tts_cfg(cfg)
    language = language or tcfg.get('language', 'vi')
    from .voice_cast import active as cast_voices
    vmap = build_voice_map(storyboard, tcfg, cast_voices(project_dir, tcfg.get('engine', 'edge'), language),
                           language=language)
    default_engine = tcfg.get('engine', 'edge')
    engines: dict[str, tts.TTSEngine] = {}

    def engine_for(spec: VoiceSpec) -> tts.TTSEngine:
        name = voices.engine_of(spec.voice, language) or default_engine
        if name not in engines:
            engines[name] = tts.get_engine(name, language=language)
        return engines[name]

    jobs: list[tuple[Line, VoiceSpec, Path]] = []
    for shot in storyboard.shots:
        shot.lines = [ln for ln in shot.lines if tts.normalize_text(ln.text)]
        for i, ln in enumerate(shot.lines):
            spec = _voice_for(ln.speaker, vmap)
            jobs.append((ln, spec, audio_dir / _audio_name(shot, i, ln, spec, engine_for(spec).name)))

    ends = (sentence_ends([j[0] for j in jobs], script_text)
            if language == "th" or _lang.is_thai(script_text) else None)
    durations = tts.run_coro(_synth_all(jobs, progress, engine_for=engine_for, ends=ends))
    for (ln, _spec, path), d in zip(jobs, durations):
        ln.audio = path.relative_to(project_dir).as_posix()
        ln.duration = round(d, 3)

    if progress:
        progress("Khớp khẩu hình", 0.0)
    use_rhubarb = lipsync and _lip.ensure_rhubarb() is not None
    with ThreadPoolExecutor(max_workers=LIPSYNC_WORKERS) as ex:
        results = list(ex.map(lambda j: _visemes_cached(j[2], j[0].text, lip_dir, use_rhubarb), jobs))
    for (ln, _s, _p), vis in zip(jobs, results):
        ln.visemes = vis

    if script_text and script_text.strip():
        pauses, matched = story_pauses(storyboard, script_text)
        layout_story(storyboard, pauses)
        total = len(pauses)
        log.info("Khoảng nghỉ theo câu chuyện: %d/%d câu đối chiếu được với kịch bản.", matched, total)
        if progress:
            progress(f"Xếp khoảng nghỉ theo đoạn văn ({matched}/{total} câu khớp kịch bản)", 0.99)
    else:
        for shot in storyboard.shots:
            layout_shot(shot)
    write_srt(storyboard, project_dir / "subtitles.srt")
    if progress:
        progress("Xong phần âm thanh", 1.0)
    return storyboard

