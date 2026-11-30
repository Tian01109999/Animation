"""Không để khung trống trong phim.

Ảnh chèn "khung đen chỉ có chữ" (insert:black_frame_text) không mang chữ nào -> trên phim chỉ còn nền tối
+ phụ đề. Shot như vậy được thay bằng phần NỐI TIẾP cảnh trước: cùng bối cảnh, cùng nhân vật, cùng khung
hình; lời thoại / phụ đề / overlay của shot giữ nguyên. Shot đầu phim (chưa có cảnh trước) mượn cảnh sau.
"""
from __future__ import annotations

import logging

from ..schema import Shot, Storyboard

log = logging.getLogger(__name__)

BLANK_INSERTS = frozenset({"black_frame_text", "black_frame", "black", "blank"})
# hiệu ứng chỉ hợp với khoảnh khắc gốc, lặp lại ở phần nối tiếp sẽ thành giật/lóe 2 lần
_ONE_OFF_EFFECTS = frozenset({"flash", "fade_white", "fade_black", "blur_in", "shake_light"})


def is_blank(shot: Shot) -> bool:
    loc = shot.location or ""
    return loc.startswith("insert:") and loc[7:] in BLANK_INSERTS and not shot.characters


def _continue_from(shot: Shot, src: Shot) -> None:
    shot.location = src.location
    shot.characters = [c.model_copy(deep=True) for c in src.characters]
    shot.framing = src.framing
    shot.focus = src.focus
    shot.camera = "static"
    shot.effects = [e for e in src.effects if e not in _ONE_OFF_EFFECTS]
    if not shot.props:
        shot.props = [p.model_copy(deep=True) for p in src.props]     # bàn / cốc của cảnh trước vẫn ở đó
    if not shot.sfx:
        shot.sfx = list(src.sfx)        # tiếng nền của cảnh trước chạy tiếp, không bị hụt giữa chừng


def fill_blank_shots(sb: Storyboard) -> list[str]:
    """Sửa tại chỗ; trả về id các shot đã đổi."""
    shots = sb.shots
    changed: list[str] = []
    for i, shot in enumerate(shots):
        if not is_blank(shot):
            continue
        src = next((s for s in reversed(shots[:i]) if not is_blank(s)), None)
        if src is None:
            src = next((s for s in shots[i + 1:] if not is_blank(s)), None)
        if src is None:
            continue
        _continue_from(shot, src)
        changed.append(shot.id)
    if changed:
        log.info("Khung trống -> nối tiếp cảnh trước: %s", ", ".join(changed))
    return changed
