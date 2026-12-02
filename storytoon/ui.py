"""Giao diện StoryToon: trang HTML/JS riêng (storytoon/web/) + API JSON (/api/...) trên FastAPI.

Không dùng Gradio. Cửa sổ desktop (WebView2) mở trang "/" của backend; việc lâu (AI phân tích, gán
assets, lồng tiếng, render) chạy thành job nền, giao diện hỏi tiến độ qua /api/jobs/<id>.
Chạy riêng để thử:  runtime\\python\\python.exe -m storytoon.ui [--port 7860] [--no-browser]
"""
from __future__ import annotations

import argparse
import logging
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable
from urllib.parse import quote

from fastapi import Request  # phải ở cấp module: FastAPI đọc chú thích kiểu dạng chuỗi (annotations)

from . import account, activity, chatgpt, config, errorlog, outputs, paths, pipeline
from .schema import Storyboard

log = logging.getLogger("storytoon.ui")

WEB = Path(__file__).with_name("web")
SHOT_HEADERS = ["Shot", "Địa điểm", "Khung", "Camera", "Nhân vật", "Lời", "Thẻ", "Giây"]


class ApiError(Exception):
    """Lỗi hiển thị cho người dùng (HTTP 400 + {'error': ...})."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


# ======================================================================= tiện ích storyboard
def _progress_to(say: Callable[[str], None]) -> pipeline.ProgressCB:
    def cb(step: str, frac: float, msg: str) -> None:
        pct = f"{frac * 100:3.0f}% " if frac >= 0 else ""
        say(f"[{pipeline.STEP_LABELS.get(step, step or '—')}] {pct}{msg}")
    return cb


def _sb_or_none(proj: str | None) -> Storyboard | None:
    if not proj:
        return None
    try:
        return pipeline.load_storyboard(pipeline.project(proj))
    except pipeline.PipelineError:
        return None


def shot_rows(sb: Storyboard | None) -> list[list[Any]]:
    if sb is None:
        return []
    rows = []
    for s in sb.shots:
        chars = ", ".join(f"{c.id}({c.action})" for c in s.characters)
        text = " / ".join(f"{ln.speaker}: {ln.text}" for ln in s.lines)
        rows.append([s.id, s.location, s.framing, s.camera, chars, text,
                     ", ".join(o.kind for o in s.overlays), round(s.duration or 0, 1) or ""])
    return rows


def _stats(sb: Storyboard | None) -> str:
    if sb is None:
        return "_Chưa có storyboard._"
    from .script import storyboard_stats
    return "**" + sb.title + "** — " + storyboard_stats(sb).summary()


def _partial_view(proj: str | None, *, running: bool = False) -> tuple[str, list[list[Any]]] | None:
    """(thông báo, các dòng shot) của phần tách dở khớp kịch bản hiện tại, hoặc None."""
    if not proj:
        return None
    try:
        part = pipeline.breakdown_partial(pipeline.project(proj))
    except Exception:  # noqa: BLE001 - chỉ là bản xem trước
        log.exception("Không đọc được phần tách dở")
        return None
    if not part:
        return None
    sb, done, total = part
    if running:
        msg = f"**Đang tách kịch bản: xong {done}/{total} đoạn** — bảng dưới là kết quả tạm thời."
    elif done < total:
        msg = (f"**Tách dở: đã xong {done}/{total} đoạn** (bảng dưới là kết quả tạm). "
               f"Bấm **Tách kịch bản** để làm tiếp từ đoạn {done + 1}, không phải làm lại từ đầu.")
    else:
        msg = f"**Đã tách đủ {total}/{total} đoạn nhưng chưa lưu xong.** Bấm **Tách kịch bản** để hoàn tất."
    return msg, shot_rows(sb)


def _shots_view(p: str, running: bool = False) -> dict[str, Any]:
    partial = _partial_view(p, running=running)
    if partial:
        return {"message": partial[0], "rows": partial[1], "partial": True}
    sb = _sb_or_none(p)
    return {"message": _stats(sb), "rows": shot_rows(sb), "partial": False}


# ======================================================================= kho assets
_CATALOG_CACHE: dict[str, Any] = {}
_CATALOG_LOCK = threading.Lock()


def _catalog(fresh: bool = False) -> dict[str, list[dict[str, Any]]]:
    """Kho assets: quét đĩa 1 lần rồi nhớ; quét lại khi bấm 'làm mới' hoặc thư mục kho đổi
    (thêm/xoá asset làm đổi mtime của assets/characters|locations|inserts)."""
    from . import asset_library
    sig = []
    for sub in ("characters", "locations", "inserts"):
        try:
            sig.append((paths.ASSETS / sub).stat().st_mtime_ns)
        except OSError:
            sig.append(0)
    with _CATALOG_LOCK:
        if fresh or _CATALOG_CACHE.get("sig") != sig:
            _CATALOG_CACHE["data"] = asset_library.catalog()
            _CATALOG_CACHE["sig"] = sig
        return _CATALOG_CACHE["data"]


THUMBS = paths.ROOT / "cache" / "thumbs"


def _thumb(src: str, width: int = 480) -> str:
    """Ảnh thu nhỏ JPEG cho bảng chọn asset (cache/thumbs, tạo 1 lần theo mtime). Lỗi -> trả ảnh gốc."""
    try:
        import hashlib

        from PIL import Image
        p = Path(src)
        st = p.stat()
        key = hashlib.sha1(f"{p}|{st.st_mtime_ns}|{width}".encode("utf-8")).hexdigest()[:20]
        out = THUMBS / f"{key}.jpg"
        if not out.exists():
            out.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(p) as im:
                im.thumbnail((width, width * 2), reducing_gap=2.0)      # thu nhỏ TRƯỚC rồi mới ghép nền
                if im.mode in ("RGBA", "LA", "P"):
                    im = im.convert("RGBA")
                    bg = Image.new("RGB", im.size, (30, 30, 34))
                    bg.paste(im, mask=im.split()[3])
                    im = bg
                tmp = out.with_suffix(f".{threading.get_ident()}.tmp")
                im.convert("RGB").save(tmp, "JPEG", quality=85)
                os.replace(tmp, out)
        return str(out)
    except Exception:  # noqa: BLE001
        return src


def _thumbs(srcs: list[str]) -> list[str]:
    """Ảnh thu nhỏ cho cả danh sách, song song nhiều luồng (giải mã PNG nhả GIL)."""
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=min(8, (os.cpu_count() or 4))) as ex:
        return list(ex.map(_thumb, srcs))


WARM_THUMBS_DELAY = 20.0


def _warm_thumbs(delay: float = WARM_THUMBS_DELAY) -> None:
    """Chạy nền sau khi app đã mở (chờ `delay` giây để không tranh ổ đĩa/CPU với bước khởi động):
    tạo sẵn ảnh thu nhỏ cho mọi asset để bảng 'Đổi asset' mở tức thì."""
    def run():
        time.sleep(delay)
        try:
            data = _catalog()
            _thumbs([e['preview'] for k in ("characters", "locations") for e in data[k] if e.get('ready')])
        except Exception:  # noqa: BLE001
            log.debug("warm thumbs failed", exc_info=True)
    threading.Thread(target=run, name="asset-thumbs", daemon=True).start()


def _target_def(sb, selected):
    if sb is None or not selected:
        return None, None
    category = 'characters' if selected.startswith('c:') else 'locations'
    definition = sb.character(selected[2:]) if category == 'characters' else sb.location(selected[2:])
    return category, definition


def _style(sb: Storyboard) -> str:
    return 'stick' if 'stick' in sb.style.lower() else 'cutout'


def _actions_of(sb: Storyboard, char_id: str) -> set[str]:
    return {c.action for shot in sb.shots for c in shot.characters if c.id == char_id}


def assets_overview(p: str, fresh: bool = False) -> dict[str, Any]:
    from . import asset_library
    if fresh:
        _catalog(True)
    sb = _sb_or_none(p)
    if sb is None:
        return {"rows": [], "ok": False, "message": "Chọn project có storyboard để xem bản gán assets.", "targets": []}
    data = _catalog()
    chars = {e['id']: e for e in data['characters']}
    locs = {e['id']: e for e in data['locations']}
    rows = []
    for c in sb.characters:
        entry = chars.get(c.asset_id)
        rows.append({"kind": "Nhân vật", "name": f"{c.name} · {c.gender}/{c.age}",
                     "asset": (asset_library.caption(entry) + (" · tự chọn" if c.asset_manual else "")) if entry
                     else "Chưa gán", "missing": entry is None})
    for loc in sb.locations:
        entry = locs.get(loc.asset_id)
        rows.append({"kind": "Bối cảnh", "name": loc.name,
                     "asset": entry.get('label', 'Chưa gán') if entry else "Chưa gán", "missing": entry is None})
    try:
        asset_library.validate(sb, data=data)
        ok, message = True, "Đủ tài sản trong kho, sẵn sàng dựng phim."
    except asset_library.MissingAssets as exc:
        ok, message = False, str(exc)
    targets = ([{"id": 'c:' + c.id, "label": 'Nhân vật · ' + c.name} for c in sb.characters]
               + [{"id": 'l:' + loc.id, "label": 'Bối cảnh · ' + loc.name} for loc in sb.locations])
    return {"rows": rows, "ok": ok, "message": message, "targets": targets}


def asset_current(p: str, selected: str) -> dict[str, Any]:
    from . import asset_library
    sb = _sb_or_none(p)
    category, definition = _target_def(sb, selected)
    if definition is None:
        return {"title": "", "label": "Chọn project có storyboard và nhân vật / địa điểm cần gán.", "image": None,
                "assigned": False}
    title = definition.name + (f" · {definition.gender}/{definition.age}" if category == 'characters' else "")
    entry = next((e for e in _catalog()[category] if e['id'] == definition.asset_id), None)
    if entry is None or not entry.get('ready'):
        return {"title": title, "label": "Chưa gán asset — bấm Đổi asset để chọn.", "image": None, "assigned": False}
    label = asset_library.caption(entry) if category == 'characters' else entry.get('label', entry['id'])
    return {"title": title, "label": label, "image": file_url(entry['preview']), "assigned": True}


def voice_cast_state(p: str) -> dict[str, Any]:
    """Giọng đọc của từng nhân vật (tab Kho assets): mặc định do AI + giọng chọn riêng."""
    from .audio import voice_cast
    pr = pipeline.project(p)
    return voice_cast.state(_sb_or_none(p), pr.dir, dict(config.get('tts', {}) or {}),
                            pipeline.project_language(pr))


def voice_cast_set(p: str, body: dict[str, Any]) -> dict[str, Any]:
    from .audio import voice_cast
    sb = _sb_or_none(p)
    cid = str(body.get('character', ''))
    if sb is None or sb.character(cid) is None:
        raise ApiError('Không có nhân vật này trong storyboard.')
    tcfg = dict(config.get('tts', {}) or {})
    voice = str(body.get('voice') or '')
    pr = pipeline.project(p)
    try:
        voice_cast.set_voice(pr.dir, cid, voice or None, tcfg.get('engine', 'edge'), pipeline.project_language(pr))
    except ValueError as exc:
        raise ApiError(str(exc)) from exc
    name = sb.character(cid).name
    msg = (f'Đã chọn giọng riêng cho {name}.' if voice else f'{name} dùng giọng mặc định (AI chọn).') + \
        ' Chạy lại bước Âm thanh để lồng tiếng theo giọng mới.'
    return {**voice_cast_state(p), "message": msg}


def _trait_choices() -> list[dict[str, str]]:
    from . import asset_library
    try:
        found = sorted({t for e in _catalog()['characters'] for t in e.get('traits', [])})
    except Exception:  # noqa: BLE001
        found = []
    return [{"value": t, "label": f"{asset_library.VI_TRAIT.get(t, t.replace('_', ' '))} / {t}"} for t in found]


def asset_candidates(p: str, selected: str, query: str = '', gender: str = '', age: str = '',
                     tags: list[str] | None = None, back: bool = False) -> dict[str, Any]:
    from . import asset_library
    sb = _sb_or_none(p)
    category, definition = _target_def(sb, selected)
    if definition is None:
        return {"people": False, "items": [], "current": None}
    entries = _catalog()[category]
    style = _style(sb)
    people = category == 'characters'
    if people:
        # chọn thủ công: hiện TOÀN BỘ nhân vật trong kho (cùng phong cách); bộ lọc giới tính / độ tuổi chỉ do
        # người dùng bật. Asset khớp giới tính + độ tuổi đứng trước, xếp theo độ phù hợp.
        actions = _actions_of(sb, definition.id)
        fits = {e['id'] for e in entries
                if asset_library._compatible(
                    definition.model_copy(update={'asset_manual': False}), e, actions)}
        entries = [e for e in entries if e.get('ready') and e.get('style') == style]
        entries = sorted(entries, key=lambda e: (e['id'] not in fits, -asset_library.score_character(definition, e)))
    else:
        entries = [e for e in entries if e.get('ready') and e.get('style') == style]
    entries = asset_library.filter_entries(entries, query=query or '', gender=(gender or None) if people else None,
                                           age=(age or None) if people else None,
                                           tags=tuple(tags or ()) if people else (), back_view=bool(back) and people)
    thumbs = _thumbs([e['preview'] for e in entries])
    def cap(e):
        if not people:
            return e.get('label', e['id'])
        text = asset_library.caption(e)
        return text if e['id'] in fits else text + ' · khác giới tính/độ tuổi'
    items = [{"id": e['id'], "caption": cap(e), "thumb": file_url(t)} for e, t in zip(entries, thumbs)]
    return {"people": people, "items": items, "current": definition.asset_id}


_ASSIGN_LOCK = threading.Lock()


def asset_assign(p: str, selected: str, asset: str) -> str:
    from . import asset_library
    if not (p and selected and asset):
        raise ApiError('Chọn nhân vật/bối cảnh và asset trước.')
    with _ASSIGN_LOCK:
        pr = pipeline.project(p)
        sb = pipeline.load_storyboard(pr)
        category, definition = _target_def(sb, selected)
        if definition is None:
            raise ApiError('Không tìm thấy nhân vật/địa điểm trong storyboard.')
        entry = next((e for e in _catalog()[category] if e['id'] == asset and e.get('ready')), None)
        if entry is None or entry.get('style') != _style(sb):
            raise ApiError('Asset không còn trong kho hoặc khác phong cách; chưa lưu. Hãy làm mới kho.')
        if category == 'characters':
            # người dùng tự chọn: mọi giới tính / độ tuổi đều được, app giữ nguyên lựa chọn này khi gán lại
            manual = definition.model_copy(update={'asset_id': asset, 'asset_manual': True})
            if not asset_library._compatible(manual, entry, _actions_of(sb, definition.id)):
                raise ApiError('Asset không có đủ động tác nhân vật cần; chưa lưu.')
            definition.asset_manual = True
        definition.asset_id = asset
        pipeline.save_storyboard(pr, sb)
    return f'Đã gán “{entry["label"]}” cho “{definition.name}” và lưu storyboard.json. Asset dùng chung trong kho không bị sửa.'


# ======================================================================= thumbnail YouTube
def thumbnail_state(p: str) -> dict[str, Any]:
    from . import thumbnail
    sb = _sb_or_none(p)
    if sb is None:
        return {"ok": False, "message": "Chưa có storyboard. Hãy tách kịch bản trước."}
    pr = pipeline.project(p)
    sug = thumbnail.suggest(sb)
    previews = {e['id']: e.get('preview') for e in _catalog()['locations'] if e.get('ready')}
    for loc in sug['locations']:
        d = sb.location(loc['id'])
        src = previews.get(d.asset_id) if d else None
        loc['thumb'] = file_url(_thumb(src, 320)) if src else None
    out = thumbnail.output_file(pr.dir)
    return {"ok": bool(sug['locations']), "message": "" if sug['locations'] else "Storyboard chưa có bối cảnh nào đã gán asset.",
            "suggest": sug, "choices": thumbnail.choices(), "state": thumbnail.load_state(pr.dir),
            "saved": file_url(out) if out.exists() else None,
            "saved_path": str(t if (t := outputs.target('thumb', p)) and t.exists() else out)}


def thumbnail_layers(p: str, body: dict[str, Any]) -> dict[str, Any]:
    from . import thumbnail
    sb = _sb_or_none(p)
    if sb is None:
        raise ApiError("Chưa có storyboard. Hãy tách kịch bản trước.")
    chars = [c for c in (body.get('characters') or []) if isinstance(c, dict)]
    try:
        with activity.work():
            res = thumbnail.build_layers(sb, pipeline.project(p).dir, str(body.get('location') or ''), chars)
    except (ValueError, FileNotFoundError) as exc:
        raise ApiError(str(exc)) from exc
    res['background']['url'] = file_url(res['background'].pop('path'))
    for c in res['characters']:
        c['url'] = file_url(c.pop('path'))
    return res


# ======================================================================= tệp (ảnh, âm thanh, video)
def _file_roots() -> list[Path]:
    return [r.resolve() for r in (paths.ASSETS, paths.PROJECTS, paths.VOICE_PREVIEWS, THUMBS)]


def file_url(path: str | Path) -> str:
    p = Path(path)
    try:
        stamp = p.stat().st_mtime_ns
    except OSError:
        stamp = 0
    return f"/api/file?p={quote(str(p))}&v={stamp}"


def safe_file(raw: str) -> Path:
    """Chỉ cho đọc tệp trong kho assets, thư mục project, mẫu giọng và ảnh thu nhỏ."""
    try:
        p = Path(raw).resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        raise ApiError('Không tìm thấy tệp.', 404) from None
    if not p.is_file() or not any(p.is_relative_to(r) for r in _file_roots()):
        raise ApiError('Không được phép đọc tệp này.', 403)
    if p.name.lower() in ('auth.json', 'credentials.json', '.env', 'config.yaml', 'config.yml'):
        raise ApiError('Không được phép đọc tệp này.', 403)
    return p


# ======================================================================= job nền
class Job:
    MAX_LINES = 4000

    def __init__(self, kind: str, project: str):
        self.id = uuid.uuid4().hex[:12]
        self.kind, self.project = kind, project
        self.lines: list[str] = []
        self.offset = 0                      # số dòng cũ đã bỏ (giữ tối đa MAX_LINES)
        self.done = False
        self.error: str | None = None
        self.result: dict[str, Any] | None = None
        self.started = time.time()
        self._lock = threading.Lock()

    def say(self, line: str) -> None:
        with self._lock:
            self.lines.append(str(line))
            extra = len(self.lines) - self.MAX_LINES
            if extra > 0:
                del self.lines[:extra]
                self.offset += extra

    def snapshot(self, since: int = 0) -> dict[str, Any]:
        with self._lock:
            start = max(0, since - self.offset)
            return {"id": self.id, "kind": self.kind, "project": self.project, "lines": self.lines[start:],
                    "next": self.offset + len(self.lines), "done": self.done, "error": self.error,
                    "result": self.result}


_JOBS: dict[str, Job] = {}
_JOBS_LOCK = threading.Lock()


def running_job(project: str) -> Job | None:
    with _JOBS_LOCK:
        return next((j for j in _JOBS.values() if j.project == project and not j.done), None)


def start_job(kind: str, project: str, work: Callable[[Callable[[str], None]], dict[str, Any] | None]) -> Job:
    with _JOBS_LOCK:
        busy = next((j for j in _JOBS.values() if j.project == project and not j.done), None)
        if busy is not None:
            raise ApiError(f'Project “{project}” đang chạy một tác vụ khác. Đợi tác vụ đó xong rồi thử lại.', 409)
        for old in [k for k, j in _JOBS.items() if j.done and time.time() - j.started > 6 * 3600]:
            _JOBS.pop(old, None)
        job = Job(kind, project)
        _JOBS[job.id] = job

    def target() -> None:
        try:
            with activity.work():
                job.result = work(job.say) or {}
        except Exception as exc:  # noqa: BLE001
            job.error = str(exc) or exc.__class__.__name__
            job.say(f"❌ LỖI: {job.error}")
            job.say(f"Chi tiết lỗi đã ghi vào {errorlog.LOG_FILE}")
            errorlog.record("Giao diện — tác vụ chạy nền", exc, task=kind)
        finally:
            job.done = True

    threading.Thread(target=target, name=f"job-{kind}", daemon=True).start()
    return job


def get_job(job_id: str) -> Job:
    with _JOBS_LOCK:
        job = _JOBS.get(job_id)
    if job is None:
        raise ApiError('Tác vụ không còn tồn tại.', 404)
    return job


# ======================================================================= project
def _project_name(name: str) -> str:
    if not name or name not in pipeline.list_projects():
        raise ApiError('Project không còn tồn tại. Hãy tải lại danh sách.', 404)
    return name


def _breakdown_job(p: str) -> Job:
    def work(say):
        pipeline.run(p, ["breakdown"], progress=_progress_to(say))
        return {}
    return start_job("breakdown", p, work)


def _ckpt_stamp(p: str) -> int:
    try:
        return (pipeline.project(p).dir / "breakdown_parts.json").stat().st_mtime_ns
    except OSError:
        return 0


# ======================================================================= cài đặt giọng đọc
def _project_languages() -> dict[str, str]:
    """{tên project: "vi" | "th"} — nhãn ngôn ngữ trên bộ chọn project."""
    from . import lang
    return {n: lang.project_language(pipeline.project(n).dir) for n in pipeline.list_projects()}


VOICE_FILTERS = [('Tất cả nguồn (CapCut + Edge)', 'all'), ('Chỉ CapCut TTS', 'capcut'), ('Chỉ Microsoft Edge TTS', 'edge')]


def _voice_state(engine: str, language: str, narrator: str | None, male: str | None, female: str | None
                 ) -> dict[str, Any]:
    """Danh sách giọng của một ngôn ngữ — gộp CapCut + Edge (có nhóm), `engine` chỉ là bộ lọc nguồn hiển thị.
    Giọng đang chọn không hợp lệ -> giọng đã lưu cho ngôn ngữ đó (hoặc mặc định)."""
    from .audio import voices
    if language not in voices.SAMPLES:
        language = 'vi'
    flt = engine if engine in ('capcut', 'edge') else None
    saved = voices.role_settings(dict(config.get('tts', {}) or {}), language)
    choices = voices.all_choices(language, flt)
    allowed = {c['value'] for c in choices}

    def pick(voice: str | None, role: str, gender: str) -> str:
        if voice in allowed:
            return voice
        if saved[role] in allowed:
            return saved[role]
        e = flt or voices.engine_of(saved[role], language) or 'edge'
        return voices.default_voice(e, language, gender)
    return {"engine": engine if engine in ('capcut', 'edge', 'all') else 'all', "language": language,
            "choices": choices,
            "narrator": pick(narrator, 'narrator', 'nam'), "male": pick(male, 'male', 'nam'),
            "female": pick(female, 'female', 'nu'), "sample_text": voices.SAMPLES[language]}


def settings_state(language: str | None = None) -> dict[str, Any]:
    from .audio import voices
    tcfg = dict(config.get('tts', {}) or {})
    language = language if language in voices.SAMPLES else tcfg.get('language', 'vi')
    roles = voices.role_settings(tcfg, language)
    state = _voice_state('all', language, roles['narrator'], roles['male'], roles['female'])
    state.update(engines=[{"label": a, "value": b} for a, b in VOICE_FILTERS],
                 languages=[{"label": a, "value": b} for a, b in voices.LANGUAGES],
                 rate=roles['rate'], watermark=config.get('render.watermark') or 'StoryToon')
    return state


def save_settings(body: dict[str, Any]) -> str:
    """Lưu giọng người kể / nam / nữ + tốc độ cho MỘT ngôn ngữ (tts.voices.<lang>); mỗi giọng thuộc CapCut hoặc Edge.
    Ngôn ngữ chính cũ (tts.language, mặc định tiếng Việt) còn ghi khoá cũ narrator_voice / default_* / engine để
    các project cũ giữ nguyên âm thanh khi giọng không đổi."""
    from .audio import voices
    if activity.busy():
        raise ApiError('Đợi tác vụ đang chạy hoàn tất trước khi đổi cài đặt giọng đọc.', 409)
    lang = str(body.get('language', ''))
    nar, m, f = str(body.get('narrator', '')), str(body.get('male', '')), str(body.get('female', ''))
    if lang not in voices.SAMPLES:
        raise ApiError('Hãy chọn lại giọng phù hợp với ngôn ngữ.')
    try:
        rt = voices.validate_any(lang, nar, m, f, str(body.get('rate', '+0%')))
    except ValueError as exc:
        raise ApiError(str(exc)) from exc
    wm = str(body.get('watermark') or 'StoryToon')[:80]
    tcfg = dict(config.get('tts', {}) or {})
    legacy_lang = tcfg.get('language', 'vi')
    updates: dict[str, Any] = {'library.style': 'cutout', 'image_provider': 'library',
                               'tts.use_character_voices': False, 'render.watermark': wm}
    engines = {voices.engine_of(v, lang) for v in (nar, m, f)}
    per_lang = (tcfg.get('voices') or {}) if isinstance(tcfg.get('voices'), dict) else {}
    entry = {'narrator': nar, 'male': m, 'female': f, 'rate': rt}
    if lang == legacy_lang:
        updates.update({'tts.narrator_voice': nar, 'tts.default_male': m, 'tts.default_female': f, 'tts.rate': rt,
                        'tts.engine': voices.engine_of(nar, lang), 'tts.language': lang})
        if len(engines) > 1 or lang in per_lang:      # trộn nguồn (khoá cũ chỉ có một bộ đọc) hoặc đã có mục riêng
            updates[f'tts.voices.{lang}'] = entry
    else:
        updates[f'tts.voices.{lang}'] = entry
    account.save_settings(updates)
    label = dict((b, a) for a, b in voices.LANGUAGES).get(lang, lang)
    return (f'Đã lưu giọng {label}. Project {label.lower()} sẽ dùng giọng mới ở lần chạy Âm thanh tiếp theo.')


_PREVIEW_LOCK = threading.Lock()


def voice_preview(body: dict[str, Any]) -> str:
    """Mẫu nghe thử: nội dung luôn do máy chủ quy định (voices.SAMPLES), không nhận văn bản từ trang."""
    from .audio.preview import get_preview
    role = str(body.get('role', 'narrator'))
    if role not in ('narrator', 'male', 'female'):
        raise ApiError('Vai nghe thử không hợp lệ.')
    voice = str(body.get(role, ''))
    from .audio import voices
    language = str(body.get('language', ''))
    # giọng thuộc bộ đọc nào thì nghe thử bằng bộ đọc đó (giọng trộn CapCut + Edge)
    engine = voices.engine_of(voice, language) or str(body.get('engine', ''))
    with _PREVIEW_LOCK:
        try:
            with activity.work():
                output = get_preview(engine, language, voice, str(body.get('rate', '+0%')))
        except Exception as exc:  # noqa: BLE001
            raise ApiError(str(exc)) from exc
    return file_url(output)


# ======================================================================= gắn vào FastAPI
def attach(app) -> None:
    """Thêm trang giao diện (/, /static) và API (/api/...) vào app FastAPI của desktop."""
    from fastapi import APIRouter, Depends
    from fastapi.staticfiles import StaticFiles
    from starlette.responses import FileResponse, HTMLResponse, JSONResponse

    # Nạp trước các module dùng chung: trang gọi nhiều API song song, nếu để mỗi luồng tự import lần đầu
    # thì vòng import trong storytoon.script có thể gây _DeadlockError.
    from . import asset_library, script  # noqa: F401
    from .audio import preview, voices  # noqa: F401
    from PIL import Image  # noqa: F401

    def mutating(request: Request) -> None:
        # Yêu cầu thay đổi dữ liệu phải có header riêng: trang khác không gửi được nếu không qua CORS.
        if request.method not in ('GET', 'HEAD') and request.headers.get('X-StoryToon') != '1':
            raise ApiError('Yêu cầu không hợp lệ.', 403)

    api = APIRouter(prefix='/api', dependencies=[Depends(mutating)])

    @app.exception_handler(ApiError)
    async def api_error(_request, exc: ApiError):
        return JSONResponse({'error': str(exc)}, status_code=exc.status, headers={'Cache-Control': 'no-store'})

    @app.get('/', include_in_schema=False)
    def index():
        page = (WEB / 'index.html').read_text(encoding='utf-8').replace('{{version}}', _version())
        return HTMLResponse(page, headers={'Cache-Control': 'no-store', 'X-Frame-Options': 'DENY'})

    app.mount('/static', StaticFiles(directory=str(WEB)), name='static')

    # ---- chung
    @api.get('/state')
    def state():
        ok, todo = account.setup_status()
        return {"version": _version(), "setup_ok": ok, "todo": list(todo), "projects": pipeline.list_projects(),
                "languages": _project_languages(),
                "default_project": config.get('app.default_project', 'demo'), "steps": [
                    {"value": s, "label": pipeline.STEP_LABELS[s]} for s in pipeline.STEPS]}

    @api.get('/file')
    def file(p: str):
        return FileResponse(safe_file(p), headers={'Cache-Control': 'private, max-age=86400'})

    @api.get('/jobs/{job_id}')
    def job(job_id: str, since: int = 0):
        return get_job(job_id).snapshot(since)

    # ---- ChatGPT
    @api.get('/gpt')
    def gpt():
        rows = chatgpt.accounts_state()
        return {"connected": any(r['connected'] for r in rows), "status": chatgpt.status(rows),
                "header": chatgpt.header(rows), "accounts": rows, "max": chatgpt.MAX_ACCOUNTS}

    def _gpt_call(fn, *args):
        try:
            return {"status": fn(*args)}
        except (OSError, RuntimeError) as exc:
            raise ApiError(str(exc)) from exc

    def _slot(body: dict | None) -> str | None:
        s = str((body or {}).get('slot') or '').strip()
        return s or None

    @api.post('/gpt/login')
    def gpt_login(body: dict | None = None):
        return _gpt_call(chatgpt.start_login, _slot(body))

    @api.post('/gpt/add')
    def gpt_add():
        return _gpt_call(chatgpt.add_account)

    @api.post('/gpt/active')
    def gpt_active(body: dict):
        return _gpt_call(chatgpt.set_active, _slot(body) or '')

    @api.post('/gpt/remove')
    def gpt_remove(body: dict):
        return _gpt_call(chatgpt.remove_account, _slot(body) or '')

    @api.post('/gpt/logout')
    def gpt_logout(body: dict | None = None):
        return _gpt_call(chatgpt.logout, _slot(body))

    # ---- cài đặt
    @api.get('/settings')
    def settings(language: str = ''):
        return settings_state(language or None)

    @api.get('/voices')
    def voices_for(engine: str, language: str, narrator: str = '', male: str = '', female: str = ''):
        return _voice_state(engine, language, narrator, male, female)

    @api.post('/settings')
    def settings_save(body: dict):
        return {"message": save_settings(body)}

    @api.post('/voice-preview')
    def preview(body: dict):
        return {"url": voice_preview(body)}

    # ---- project
    @api.get('/projects')
    def projects():
        return {"projects": pipeline.list_projects(), "languages": _project_languages()}

    @api.post('/projects')
    def project_new(body: dict):
        name = str(body.get('name') or '').strip()
        if not name:
            raise ApiError('Nhập tên project trước.')
        language = str(body.get('language') or 'vi')
        if language not in ('vi', 'th'):
            raise ApiError('Ngôn ngữ project không hợp lệ.')
        pr = pipeline.new_project(name[:120], language=language)
        return {"name": pr.name, "projects": pipeline.list_projects(), "languages": _project_languages()}

    @api.delete('/projects/{name}')
    def project_delete(name: str):
        _project_name(name)
        if running_job(name):
            raise ApiError('Project đang chạy tác vụ; đợi xong rồi xóa.', 409)
        try:
            pipeline.delete_project(name)
        except (OSError, RuntimeError) as exc:
            raise ApiError(str(exc)) from exc
        return {"projects": pipeline.list_projects(), "languages": _project_languages()}

    @api.get('/projects/{name}/script')
    def script(name: str):
        pr = pipeline.project(_project_name(name))
        text = pr.script.read_text(encoding="utf-8") if pr.script.exists() else ""
        job = running_job(name)
        return {"text": text, "view": _shots_view(name, running=bool(job and job.kind == 'breakdown')),
                "job": job.id if job else None, "job_kind": job.kind if job else None}

    @api.put('/projects/{name}/script')
    def script_save(name: str, body: dict):
        pr = pipeline.project(_project_name(name))
        if running_job(name):
            raise ApiError('Project đang chạy tác vụ; đợi xong rồi sửa kịch bản.', 409)
        pr.script.write_text(str(body.get('text') or ''), encoding="utf-8")
        return {"message": "Đã lưu script.txt."}

    @api.get('/projects/{name}/shots')
    def shots(name: str, running: bool = False):
        _project_name(name)
        return {**_shots_view(name, running=running), "stamp": _ckpt_stamp(name)}

    @api.post('/projects/{name}/breakdown')
    def breakdown(name: str, body: dict):
        pr = pipeline.project(_project_name(name))
        if running_job(name):
            raise ApiError('Project đang chạy tác vụ khác. Đợi xong rồi thử lại.', 409)
        if 'text' in body:
            pr.script.write_text(str(body.get('text') or ''), encoding="utf-8")
        return {"job": _breakdown_job(name).id}

    # ---- kho assets
    @api.get('/projects/{name}/assets')
    def assets(name: str, fresh: bool = False):
        return assets_overview(_project_name(name), fresh)

    @api.get('/projects/{name}/assets/current')
    def assets_current(name: str, target: str):
        return asset_current(_project_name(name), target)

    @api.get('/projects/{name}/assets/candidates')
    def assets_candidates(name: str, target: str, query: str = '', gender: str = '', age: str = '',
                          tags: str = '', back: bool = False):
        return asset_candidates(_project_name(name), target, query, gender, age,
                                [t for t in tags.split(',') if t], back)

    @api.get('/projects/{name}/voices')
    def project_voices(name: str):
        return voice_cast_state(_project_name(name))

    @api.post('/projects/{name}/voices')
    def project_voices_set(name: str, body: dict):
        p = _project_name(name)
        if running_job(name):
            raise ApiError('Project đang chạy tác vụ; đợi xong rồi đổi giọng.', 409)
        return voice_cast_set(p, body)

    @api.get('/traits')
    def traits():
        return {"traits": _trait_choices()}

    @api.post('/projects/{name}/assets/assign')
    def assets_assign(name: str, body: dict):
        _project_name(name)
        if running_job(name):
            raise ApiError('Project đang chạy tác vụ; đợi xong rồi đổi asset.', 409)
        return {"message": asset_assign(name, str(body.get('target', '')), str(body.get('asset', '')))}

    @api.post('/projects/{name}/assets/auto')
    def assets_auto(name: str):
        p = _project_name(name)

        def work(say):
            with _ASSIGN_LOCK:      # bấm "AI gán" = để AI chọn lại cả nhân vật người dùng đã tự chọn
                pr = pipeline.project(p)
                if pr.storyboard.exists():
                    sb = pipeline.load_storyboard(pr)
                    if any(c.asset_manual for c in sb.characters):
                        for c in sb.characters:
                            c.asset_manual = False
                        pipeline.save_storyboard(pr, sb)
            pipeline.run(p, ['assets'], force=['assets'], progress=_progress_to(say))
            return {}
        return {"job": start_job('assets', p, work).id}

    # ---- thumbnail YouTube
    @api.get('/projects/{name}/thumbnail')
    def thumb_state(name: str):
        return thumbnail_state(_project_name(name))

    @api.post('/projects/{name}/thumbnail/layers')
    def thumb_layers(name: str, body: dict):
        return thumbnail_layers(_project_name(name), body)

    @api.post('/projects/{name}/thumbnail/save')
    def thumb_save(name: str, body: dict):
        from . import thumbnail
        pr = pipeline.project(_project_name(name))
        try:
            out = thumbnail.save(pr.dir, str(body.get('image') or ''), body.get('state'))
        except ValueError as exc:
            raise ApiError(str(exc)) from exc
        where = out
        try:
            where = outputs.export('thumb', name, out) or out
        except OSError as exc:
            raise ApiError(f'Đã lưu trong project nhưng không chép được ra thư mục đã chọn: {exc}') from exc
        return {"url": file_url(out), "path": str(where),
                "message": f"Đã lưu thumbnail 1280×720 ({out.stat().st_size // 1024} KB): {where}"}

    # ---- thư mục lưu phim / thumbnail
    @api.get('/output-folders')
    def output_folders():
        return outputs.state()

    @api.post('/output-folders')
    def output_folders_save(body: dict):
        kind = str(body.get('kind', ''))
        if kind not in outputs.KEYS:
            raise ApiError('Loại thư mục không hợp lệ.')
        try:
            value = outputs.set_folder(kind, str(body.get('path') or ''))
        except ValueError as exc:
            raise ApiError(str(exc)) from exc
        label = outputs.LABELS[kind]
        msg = (f'Sẽ lưu {label} vào: {value}' if value
               else f'Dùng mặc định: lưu {label} trong thư mục project.')
        return {**outputs.state(), "message": msg}

    @api.post('/projects/{name}/output-folders/open')
    def output_folder_open(name: str, body: dict):
        kind = str(body.get('kind', ''))
        if kind not in outputs.KEYS:
            raise ApiError('Loại thư mục không hợp lệ.')
        try:
            return {"path": str(outputs.open_folder(kind, pipeline.project(_project_name(name)).dir))}
        except OSError as exc:
            raise ApiError(f'Không mở được thư mục: {exc}') from exc

    @api.post('/projects/{name}/final/export')
    def final_export(name: str):
        f = pipeline.project(_project_name(name)).final
        if not f.exists():
            raise ApiError('Project chưa có phim. Bấm Chạy tất cả để dựng.')
        if outputs.folder('video') is None:
            raise ApiError('Chưa chọn thư mục lưu phim.')
        try:
            dst = outputs.export('video', name, f)
        except OSError as exc:
            raise ApiError(f'Không chép được phim: {exc}') from exc
        return {"message": f"Đã lưu phim vào: {dst}"}

    # ---- xuất phim
    @api.get('/projects/{name}/final')
    def final(name: str):
        f = pipeline.project(_project_name(name)).final
        return {"url": file_url(f) if f.exists() else None}

    @api.post('/projects/{name}/run')
    def run(name: str, body: dict):
        p = _project_name(name)
        steps = [s for s in (body.get('steps') or []) if s in pipeline.STEPS]
        want = steps or list(pipeline.STEPS)
        # Âm thanh + Dựng phim được tích -> luôn làm lại; Tách kịch bản / Tài sản chỉ làm lại khi "Làm lại từ đầu"
        forced = [s for s in want if s in ("audio", "render")]
        if body.get('force'):
            forced = [s for s in want if s != "breakdown"]

        def work(say):
            res = pipeline.run(p, steps or None, force=forced, progress=_progress_to(say))
            t = (res or {}).get("timings", {})
            if t:
                say("Thời gian: " + ", ".join(f"{pipeline.STEP_LABELS[k]} {v:.0f}s" for k, v in t.items()))
            f = pipeline.project(p).final
            if f.exists() and (not steps or 'render' in steps) and outputs.folder('video') is not None:
                say(f"Đang lưu phim vào thư mục đã chọn: {outputs.target('video', p)}")
                say(f"✅ Đã lưu phim: {outputs.export('video', p, f)}")
            return {"final": file_url(f) if f.exists() else None}
        return {"job": start_job('run', p, work).id}

    app.include_router(api)


def _version() -> str:
    from . import __version__
    return __version__


def main(argv: list[str] | None = None) -> int:
    """Chạy giao diện trong trình duyệt (để thử/phát triển). Bản desktop dùng storytoon.desktop_server."""
    import secrets
    import webbrowser

    import uvicorn

    from .desktop_server import build_app
    ap = argparse.ArgumentParser(prog="storytoon.ui")
    ap.add_argument("--port", type=int, default=7860)
    ap.add_argument("--no-browser", action="store_true")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    errorlog.install()
    app = build_app(secrets.token_hex(32))
    if not a.no_browser:
        threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{a.port}/")).start()
    uvicorn.run(app, host="127.0.0.1", port=a.port, log_level="warning")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
