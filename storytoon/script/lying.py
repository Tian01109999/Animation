"""Chuẩn hoá cảnh người nằm (ngủ / bất tỉnh / chết) trong storyboard — không cần gọi lại AI.

Chạy khi hậu xử lý bản tách mới (postprocess.finalize) và khi dựng phim (pipeline.load_render_storyboard),
nên storyboard tách từ bản cũ cũng được sửa:
  1. Nhân vật có mô tả tư thế (`pose`) "nằm …" nhưng action đứng (idle/talk/…) -> sleep | dead | lie.
  2. Shot không có nhân vật nhưng lời kể "Lan đang nằm…", "Thu đang ngủ…" -> thêm nhân vật đó nằm.
  3. Lời kể "thi thể (của) Lan" / "xác Lan" mà Lan không có trong khung -> thêm Lan (dead) vào slot trống.
Chọn ngủ/chết theo chính câu đó và câu kế tiếp ("…tắt thở"). Chỗ nằm (giường/sofa/sàn) do renderer quyết định
theo `pose` + lời kể (render/lie_spots.py).
"""
from __future__ import annotations

import re

from ..schema import CharacterInShot, Storyboard

LYING = ("lie", "sleep", "dead")
REPLACEABLE = {"idle", "talk", "sit", "scared", "walk", "nod", "shake_head", "lie"}
LIE_WORDS = re.compile(r"(?<!\w)nằm(?!\w)|ngủ|bất tỉnh|bất động|ngất|hôn mê|thi thể|(?<!\w)xác(?!\w)|tắt thở|"
                       r"đã chết|chết rồi|gục", re.I)
DEAD_WORDS = re.compile(r"thi thể|(?<!\w)xác(?!\w)|tắt thở|(?<!cái )chết|bất tỉnh|bất động|ngất|hôn mê|gục|"
                        r"vũng máu|đầy máu", re.I)
SLEEP_WORDS = re.compile(r"ngủ", re.I)
UPRIGHT_WORDS = re.compile(r"ngồi|đứng|tựa|dậy|bước|đi lại", re.I)
# "bạn trai Lan vẫn nằm…" là bạn trai nằm, không phải Lan
RELATION = re.compile(r"(?:bạn trai|bạn gái|người yêu|chồng|vợ|mẹ|bố|cha|con|em gái|em trai|anh trai|chị gái|"
                      r"ông nội|bà nội|của)\s*$", re.I)
SLOTS = ("center", "left", "right", "far_left", "far_right")


def classify(text: str, context: str = "") -> str:
    """'dead' | 'sleep' | 'lie' theo câu mô tả (ưu tiên) rồi tới ngữ cảnh kế tiếp."""
    if DEAD_WORDS.search(text or ""):
        return "dead"
    if SLEEP_WORDS.search(text or ""):
        return "sleep"
    if DEAD_WORDS.search(context or ""):
        return "dead"
    return "lie"


def _shot_text(shot) -> str:
    return " ".join(ln.text for ln in shot.lines)


def _name_patterns(sb: Storyboard) -> list[tuple[str, re.Pattern, re.Pattern]]:
    out = []
    for c in sb.characters:
        name = (c.name or "").strip()
        if len(name) < 2:
            continue
        n = re.escape(name)
        verb = re.compile(rf"(?<!\w){n}(?!\w)\s+(?:(?!và\b|với\b)\S+\s+){{0,2}}?"
                          r"(nằm|ngủ say|ngủ thiếp|ngủ lơ mơ|đang ngủ|ngủ|bất tỉnh|ngất|tắt thở|đã chết)", re.I)
        body = re.compile(rf"(?:thi thể|xác)\s+(?:của\s+)?{n}(?!\w)", re.I)
        out.append((c.id, verb, body))
    return out


def _free_slot(shot) -> str:
    used = {c.slot for c in shot.characters}
    return next((s for s in SLOTS if s not in used), "center")


def normalize(sb: Storyboard) -> Storyboard:
    """Sửa tại chỗ và trả về sb. Không đụng shot insert (không có nhân vật)."""
    names = _name_patterns(sb)
    last_pose: dict[tuple[str, str], str] = {}     # (nhân vật, bối cảnh) -> mô tả chỗ nằm gần nhất
    shots = sb.shots
    for i, shot in enumerate(shots):
        if shot.location.startswith("insert:"):
            continue
        text = _shot_text(shot)
        nxt = _shot_text(shots[i + 1]) if i + 1 < len(shots) else ""
        # 1) mô tả tư thế nằm nhưng action đứng
        for c in shot.characters:
            pose = c.pose or ""
            if c.action in REPLACEABLE and LIE_WORDS.search(pose) and not UPRIGHT_WORDS.search(pose):
                c.action = classify(pose, text if c.action == "lie" else "")
            if c.action in LYING:
                if pose:
                    last_pose[(c.id, shot.location)] = pose
                if c.action == "dead":
                    c.expression = "neutral"          # người chết: mặt không biểu cảm
                elif c.action == "sleep" and c.expression not in ("neutral", "sad", "tired"):
                    c.expression = "neutral"
        present = {c.id for c in shot.characters}
        # 2) + 3) lời kể nhắc người đang nằm / thi thể mà người đó không có trong khung
        for cid, verb, body in names:
            if cid in present:
                continue
            m = None
            if not shot.characters:
                m = next((x for x in verb.finditer(text) if not RELATION.search(text[:x.start()])), None)
            b = body.search(text)
            if not (m or b):
                continue
            if b:
                action = "dead"
                sentence = text[max(0, b.start() - 40): b.end() + 60]
            else:
                sentence = text[m.start(): m.end() + 80]
                action = "sleep" if "ngủ" in m.group(1).lower() and not DEAD_WORDS.search(sentence) \
                    else classify(sentence, nxt)
            sentence = sentence.strip()
            pose = last_pose.get((cid, shot.location)) or \
                (sentence if re.search(r"nằm|ngủ", sentence, re.I) else "nằm: " + sentence)[:120]
            shot.characters.append(CharacterInShot(id=cid, slot=_free_slot(shot), action=action, pose=pose))
            present.add(cid)
            last_pose[(cid, shot.location)] = pose
    return sb
