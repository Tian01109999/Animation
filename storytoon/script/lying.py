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
# xác / người nằm bị di chuyển -> vị trí mới thành mốc
MOVE_BODY = re.compile(r"khiêng|(?<!\w)bế(?!\w)|cõng|xốc|(?:kéo|lôi|mang|đưa|chuyển|dời|nhấc|lật|đặt|kê)\s+"
                       r"(?:\S+\s+){0,2}?(?:xác|thi thể|người|lên|xuống|ra|đi|vào)|đỡ (?:\S+\s+)?(?:dậy|lên|ngồi)|"
                       r"khâm liệm|(?<!\w)liệm(?!\w)|nhập quan|chôn|hạ huyệt|quàn|di chuyển", re.I)
KEEP_SHOTS = 15                         # giữ thi thể trong khung tối đa chừng này shot sau lần xuất hiện gần nhất
LOCK_SHOTS = 40                         # quá chừng này shot không thấy người nằm -> cảnh khác, lấy mốc mới
PRESENCE_FRAMING = ("wide", "medium")   # shot cận không tự thêm thi thể (khung hẹp, dễ che người nói)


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
    keep_bodies(sb)
    return sb


def keep_bodies(sb: Storyboard) -> Storyboard:
    """Người nằm (ngủ / bất tỉnh / chết) giữ nguyên chỗ trong cùng bối cảnh khi chưa ai di chuyển:
      - các shot sau cùng bối cảnh: cùng slot, hướng, góc nhìn, mô tả chỗ nằm như lần đầu (người khác đứng
        trùng slot đó thì đổi chỗ cho nhau);
      - thi thể (dead) đã có người chứng kiến, vắng mặt ở shot rộng / vừa cùng bối cảnh trong KEEP_SHOTS shot
        -> thêm lại đúng chỗ cũ.
    Lời kể khiêng / bế / kéo xác / liệm… -> vị trí ở shot đó thành mốc mới; nhân vật xuất hiện đứng / ngồi ở bối
    cảnh đó -> bỏ mốc (đã dậy / còn sống)."""
    state: dict[tuple[str, str], dict] = {}
    for i, shot in enumerate(sb.shots):
        loc = shot.location
        if loc.startswith("insert:"):
            continue
        moved = bool(MOVE_BODY.search(" ".join([_shot_text(shot)] + [c.pose or "" for c in shot.characters])))
        present = {c.id for c in shot.characters}
        witnessed = any(c.action not in LYING for c in shot.characters)
        for c in list(shot.characters):
            key = (c.id, loc)
            if c.action not in LYING:
                state.pop(key, None)
                continue
            ref = state.get(key)
            if ref is None or moved or i - ref["last"] > LOCK_SHOTS:
                state[key] = {"slot": c.slot, "facing": c.facing, "view": c.view, "pose": c.pose,
                              "action": c.action, "last": i, "seen": witnessed}
                continue
            ref["seen"] = ref["seen"] or witnessed
            if c.slot != ref["slot"]:
                other = next((o for o in shot.characters if o is not c and o.slot == ref["slot"]), None)
                if other is not None:
                    other.slot = c.slot           # người đứng trùng chỗ xác: đổi sang chỗ AI đã ghi cho xác
                c.slot = ref["slot"]
            c.facing, c.view = ref["facing"], ref["view"]
            if ref["pose"]:
                c.pose = ref["pose"]
            ref["last"] = i
        # shot quay qua vai (có người view=back ở tiền cảnh): khung bị người trước mặt chiếm, không tự thêm xác
        if moved or not shot.characters or shot.framing not in PRESENCE_FRAMING or \
                any(c.view == "back" or c.pose == "over_shoulder" for c in shot.characters):
            continue
        for (cid, l), ref in state.items():
            # chỉ thi thể đã có người sống chứng kiến cùng khung (phát hiện xác, khóc bên xác…); shot minh hoạ
            # lời kể tóm tắt ("Hạnh đã chết…", người chết nằm một mình) không phải xác thật nằm ở đó
            if l != loc or cid in present or ref["action"] != "dead" or not ref["seen"] \
                    or i - ref["last"] > KEEP_SHOTS:
                continue
            if any(o.slot == ref["slot"] for o in shot.characters):
                continue
            shot.characters.append(CharacterInShot(id=cid, slot=ref["slot"], action="dead", expression="neutral",
                                                   facing=ref["facing"], view=ref["view"], pose=ref["pose"]))
            present.add(cid)
    return sb
