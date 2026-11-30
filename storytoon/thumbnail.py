"""Thumbnail YouTube: gợi ý bối cảnh + nhân vật từ storyboard, vẽ từng lớp (nền, từng nhân vật nền trong suốt).

Giao diện (tab Thumbnail) tự ghép các lớp trên canvas 1280×720 (kéo thả, phóng to, lật, bóng đen, viền) rồi gửi
ảnh JPEG đã ghép về để lưu `projects/<tên>/thumbnail.jpg`. Không chèn chữ — người dùng tự thêm.

Vẽ bằng skia CPU với rig nạp riêng (không dùng bản rig đã đưa lên GPU của tiến trình dựng phim), nên chạy được
song song với bước dựng phim mà không đụng ngữ cảnh OpenGL.
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import threading
from collections import Counter
from pathlib import Path
from typing import Any

from .schema import CharacterInShot, Storyboard

VERSION = 1
W, H = 1280, 720
CHAR_K = 1.2                  # px ảnh lớp nhân vật / đơn vị canvas puppet (người lớn ~1100 px)
REF_HEIGHT = 1000 * CHAR_K    # chiều cao tham chiếu để giao diện quy đổi tỉ lệ giữa các nhân vật
BG_MAX_W = 2560
MAX_UPLOAD = 6 * 1024 * 1024

# Động tác hợp làm thumbnail (bỏ đi/ngồi cần ghế/gật đầu... vì ảnh tĩnh trông vô nghĩa)
ACTIONS = ["idle", "scared", "point", "hold_head", "cover_mouth", "cover_face", "cross_arms", "think", "facepalm",
           "hand_on_chest", "phone_call", "pray", "kneel", "shake_head", "talk", "run", "dead", "sleep", "lie"]
ACTION_LABELS = {
    "idle": "Đứng yên", "scared": "Sợ hãi", "point": "Chỉ tay", "hold_head": "Ôm đầu", "cover_mouth": "Che miệng",
    "cover_face": "Che mặt", "cross_arms": "Khoanh tay", "think": "Suy nghĩ", "facepalm": "Ôm trán",
    "hand_on_chest": "Tay đặt ngực", "phone_call": "Gọi điện", "pray": "Chắp tay", "kneel": "Quỳ",
    "shake_head": "Lắc đầu", "talk": "Đang nói", "run": "Chạy", "dead": "Nằm chết", "sleep": "Nằm ngủ",
    "lie": "Nằm",
}
EXPRESSIONS = ["neutral", "scared", "shocked", "surprised", "angry", "evil", "smirk", "sad", "crying", "nervous",
               "tired", "happy"]
EXPRESSION_LABELS = {
    "neutral": "Bình thường", "scared": "Sợ hãi", "shocked": "Sốc", "surprised": "Ngạc nhiên", "angry": "Giận dữ",
    "evil": "Nham hiểm", "smirk": "Nhếch mép", "sad": "Buồn", "crying": "Khóc", "nervous": "Lo lắng",
    "tired": "Mệt mỏi", "happy": "Vui",
}
# biểu cảm "ăn" thumbnail hơn được ưu tiên khi nhân vật dùng nhiều biểu cảm
_DRAMA = {"shocked": 6, "scared": 6, "evil": 5, "angry": 5, "crying": 4, "surprised": 4, "smirk": 3, "nervous": 3,
          "sad": 2, "tired": 1, "happy": 1}
_TENSE_MOODS = ("horror", "tense", "suspense", "scary", "mystery", "dark")

_LOCK = threading.Lock()


# ======================================================================= gợi ý
def suggest(sb: Storyboard) -> dict[str, Any]:
    """Bối cảnh quan trọng (cao trào) + nhân vật xếp theo độ quan trọng, kèm vai và động tác/biểu cảm gợi ý."""
    lines: Counter[str] = Counter()
    shots: Counter[str] = Counter()
    exprs: dict[str, Counter[str]] = {}
    acts: dict[str, Counter[str]] = {}
    dead: Counter[str] = Counter()
    n_shots: Counter[str] = Counter()
    drama: Counter[str] = Counter()
    for s in sb.shots:
        for ln in s.lines:
            if ln.speaker and ln.speaker != "narrator":
                lines[ln.speaker] += 1
        if s.location.startswith("insert:") or sb.location(s.location) is None:
            continue
        n_shots[s.location] += 1
        acts_here = {c.action for c in s.characters}
        exprs_here = {c.expression for c in s.characters}
        # cao trào: có xác / người nằm, nhạc căng, biểu cảm sốc-sợ, hiệu ứng
        drama[s.location] += (4.0 * ("dead" in acts_here) + 1.0 * bool(acts_here & {"lie", "sleep"})
                              + 1.0 * ((s.music_mood or "").lower() in _TENSE_MOODS)
                              + 0.5 * bool(exprs_here & {"shocked", "scared", "evil", "angry"})
                              + 0.5 * bool(s.effects))
        for c in s.characters:
            shots[c.id] += 1
            exprs.setdefault(c.id, Counter())[c.expression] += 1
            acts.setdefault(c.id, Counter())[c.action] += 1
            if c.action == "dead":
                dead[c.id] += 1
    # số shot chỉ tính căn bậc hai: bối cảnh khung truyện (kể lại, hỏi cung...) nhiều shot nhưng ít kịch tính
    loc_score = {lid: 2.0 * n ** 0.5 + drama[lid] for lid, n in n_shots.items()}
    known = {c.id for c in sb.characters}
    rank = sorted(known, key=lambda cid: (-(lines[cid] * 2 + shots[cid]), cid))
    rank = [cid for cid in rank if (d := sb.character(cid)) is not None and d.asset_id]
    main = rank[0] if rank else None
    victims = sorted((cid for cid in dead if cid != main and cid in rank), key=lambda cid: (-dead[cid], cid))
    chars = []
    for cid in rank:
        d = sb.character(cid)
        if cid in victims:
            role, action, expr = "victim", "dead", "neutral"
        else:
            role = "main" if cid == main else "support"
            ex = exprs.get(cid, Counter())
            drama = [e for e in ex if e in _DRAMA]
            expr = max(drama, key=lambda e: (ex[e] * _DRAMA[e], e)) if drama else (
                "scared" if role == "main" else "neutral")
            ac = acts.get(cid, Counter())
            good = [a for a in ac if a in ACTIONS and a not in ("idle", "talk", "run", "dead", "sleep", "lie")]
            action = max(good, key=lambda a: (ac[a], a)) if good else "idle"
        chars.append({"id": cid, "name": d.name, "gender": d.gender, "age": d.age, "role": role,
                      "lines": lines[cid], "shots": shots[cid], "action": action, "expression": expr})
    # mặc định: nhân vật chính + 1 nạn nhân (chết nhiều cảnh nhất) + 2 người quan trọng tiếp theo
    first_victim = victims[0] if victims else None
    support = 0
    for c in chars:
        if c["role"] == "support":
            support += 1
        c["on"] = c["role"] == "main" or c["id"] == first_victim or (c["role"] == "support" and support <= 2)
    locs = [{"id": loc.id, "name": loc.name, "score": round(loc_score.get(loc.id, 0.0), 1)}
            for loc in sb.locations if loc.asset_id]
    locs.sort(key=lambda x: -x["score"])
    return {"location": locs[0]["id"] if locs else None, "locations": locs, "characters": chars,
            "layout": "mystery" if first_victim else "hero"}


def choices() -> dict[str, Any]:
    return {"actions": [{"value": a, "label": ACTION_LABELS[a]} for a in ACTIONS],
            "expressions": [{"value": e, "label": EXPRESSION_LABELS[e]} for e in EXPRESSIONS]}


# ======================================================================= vẽ lớp
def _dir(project_dir: Path) -> Path:
    return Path(project_dir) / "thumbnail"


def _key(*parts: Any) -> str:
    return hashlib.sha1("|".join(str(p) for p in (VERSION, *parts)).encode("utf-8")).hexdigest()[:16]


def _stamp(folder: Path) -> int:
    try:
        return max([folder.stat().st_mtime_ns] + [f.stat().st_mtime_ns for f in folder.iterdir()])
    except OSError:
        return 0


def render_character(asset_id: str, action: str, expression: str, out: Path) -> tuple[int, int]:
    """Nhân vật toàn thân (hoặc nằm) trên nền trong suốt, cắt sát khung bao. Trả (w, h)."""
    import skia

    from .paths import CHARACTERS
    from .render import rig as rig_mod
    from .render.actions import Animator, load_action
    from .render.compositor import _draw_hold
    from .render.skutil import save_png
    action = action if action in ACTIONS else "idle"
    expression = expression if expression in EXPRESSIONS else "neutral"
    folder = Path(CHARACTERS) / asset_id
    rig = rig_mod._load_cached.__wrapped__(str(folder), 0)     # bản riêng, ảnh CPU (không phải texture GPU)
    if rig is None:
        raise FileNotFoundError(f"Không đọc được asset nhân vật {asset_id}")
    act = load_action(action)
    cis = CharacterInShot(id=asset_id, action=action, expression=expression)
    anim = Animator(rig, cis, "thumbnail", [], 4.0)
    anim.blinks = []
    t = (act.duration * 0.55) if act.loop else act.duration
    st = anim.frame(t)
    l, tp, r, b = rig.posed_bbox(st.pose)
    pad = 0.03 * rig.height
    l, tp, r, b = l - pad, tp - pad, r + pad, b + pad
    w, h = max(1, int((r - l) * CHAR_K)), max(1, int((b - tp) * CHAR_K))
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    c.clear(skia.ColorTRANSPARENT)
    base = skia.Matrix.Scale(CHAR_K, CHAR_K)
    base.preTranslate(-l, -tp)
    paint = skia.Paint(AntiAlias=True)
    if getattr(anim, "lifeless", False):        # nạn nhân: đen trắng như trong phim
        from .render.post import lifeless_paint
        paint = lifeless_paint(paint)
    rig.draw(c, base, st.pose, st.slots, paint)
    if act.hold:
        _draw_hold(c, rig, base, st.pose, act.hold)
    save_png(surf.makeImageSnapshot(), out)
    return w, h


def render_background(location_id: str, time_of_day: str | None, out: Path) -> tuple[int, int]:
    """Cả bối cảnh (nền + tiền cảnh), chỉnh màu như trong phim, thu về tối đa 2560 px ngang. JPEG."""
    import numpy as np
    import skia
    from PIL import Image

    from .render.location import load_location
    from .render.post import graded_paint
    from .render.skutil import SAMPLING
    loc = load_location(location_id, None, time_of_day)
    bw, bh = loc.size
    s = min(1.0, BG_MAX_W / bw)
    w, h = max(1, round(bw * s)), max(1, round(bh * s))
    surf = skia.Surface(w, h)
    c = surf.getCanvas()
    c.clear(skia.ColorBLACK)
    tod = loc.time_of_day if not loc.is_insert else "neutral"
    p = graded_paint(tod)
    for im, _par in loc.layers + loc.near:
        im = im.makeRasterImage() if im.isTextureBacked() else im
        c.drawImageRect(im, skia.Rect.MakeWH(bw, bh), skia.Rect.MakeWH(w, h), SAMPLING, p,
                        skia.Canvas.kFast_SrcRectConstraint)
    arr = surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.ascontiguousarray(arr[..., :3]), "RGB").save(out, "JPEG", quality=92)
    return w, h


def build_layers(sb: Storyboard, project_dir: Path, location: str,
                 characters: list[dict[str, Any]]) -> dict[str, Any]:
    """Vẽ (hoặc lấy lại từ cache) ảnh nền + ảnh từng nhân vật đã chọn. Trả đường dẫn và kích thước."""
    from .paths import CHARACTERS, LOCATIONS
    ldef = sb.location(location)
    if ldef is None or not ldef.asset_id:
        raise ValueError("Bối cảnh chưa có trong storyboard hoặc chưa gán asset.")
    folder = _dir(project_dir) / "layers"
    folder.mkdir(parents=True, exist_ok=True)
    with _LOCK:
        lkey = _key("bg", ldef.asset_id, ldef.time_of_day, _stamp(Path(LOCATIONS) / ldef.asset_id))
        bg = folder / f"bg_{lkey}.jpg"
        size = _cached_size(bg)
        if size is None:
            size = render_background(ldef.asset_id, ldef.time_of_day, bg)
        out = {"background": {"path": str(bg), "w": size[0], "h": size[1], "location": location},
               "characters": [], "ref_height": REF_HEIGHT}
        for sel in characters[:8]:
            d = sb.character(str(sel.get("id", "")))
            if d is None or not d.asset_id:
                continue
            action, expr = str(sel.get("action") or "idle"), str(sel.get("expression") or "neutral")
            ckey = _key("char", d.asset_id, action, expr, _stamp(Path(CHARACTERS) / d.asset_id),
                        "bw2" if action == "dead" else "")      # người chết đen trắng: bỏ ảnh cache cũ
            f = folder / f"char_{d.id}_{ckey}.png"
            size = _cached_size(f)
            if size is None:
                size = render_character(d.asset_id, action, expr, f)
            out["characters"].append({"id": d.id, "name": d.name, "path": str(f), "w": size[0], "h": size[1],
                                      "action": action, "expression": expr,
                                      "lying": action in ("dead", "sleep", "lie")})
    return out


def _cached_size(p: Path) -> tuple[int, int] | None:
    if not p.exists():
        return None
    try:
        from PIL import Image
        with Image.open(p) as im:
            return im.size
    except OSError:
        return None


# ======================================================================= lưu
def state_file(project_dir: Path) -> Path:
    return _dir(project_dir) / "state.json"


def output_file(project_dir: Path) -> Path:
    return Path(project_dir) / "thumbnail.jpg"


def load_state(project_dir: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(state_file(project_dir).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def save(project_dir: Path, image_data_url: str, state: dict[str, Any] | None) -> Path:
    """Lưu ảnh JPEG đã ghép từ giao diện (data URL) thành thumbnail.jpg, kèm trạng thái bố cục để mở lại."""
    from PIL import Image
    head, _, b64 = str(image_data_url or "").partition(",")
    if head not in ("data:image/jpeg;base64", "data:image/png;base64") or not b64:
        raise ValueError("Ảnh thumbnail không hợp lệ.")
    if len(b64) > MAX_UPLOAD * 4 // 3:
        raise ValueError("Ảnh thumbnail quá lớn.")
    raw = base64.b64decode(b64, validate=True)
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        if im.size != (W, H):
            raise ValueError(f"Ảnh thumbnail phải đúng {W}×{H}.")
        rgb = im.convert("RGB")
    out = output_file(project_dir)
    tmp = out.with_suffix(".tmp.jpg")
    quality = 92
    while True:        # YouTube giới hạn 2 MB
        rgb.save(tmp, "JPEG", quality=quality, optimize=True)
        if tmp.stat().st_size <= 2 * 1024 * 1024 - 4096 or quality <= 60:
            break
        quality -= 8
    tmp.replace(out)
    if isinstance(state, dict):
        sf = state_file(project_dir)
        sf.parent.mkdir(parents=True, exist_ok=True)
        sf.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    return out
