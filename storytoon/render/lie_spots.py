"""Chỗ nằm (giường / nệm / sofa nhìn ngang) của các bối cảnh, toạ độ ảnh nền 3840×2160.

`y` = mặt nệm (lưng người nằm chạm đường này), `x` = giữa chỗ nằm, `length` = chiều dài nằm được (px nền);
người nằm được thu nhỏ nếu dài hơn. Khoá theo id bối cảnh gốc (bỏ hậu tố biến thể "__night"...).
Để ở đây thay vì location.json: thêm chỗ nằm không làm đổi hash -> không render lại các shot khác của bối cảnh.

Giường nhìn từ cuối giường (ICU, chạy thận...) không có ở đây: dùng slot giường có `clip_bottom` sẵn của bối cảnh
(người thẳng sau mép chăn, nhắm mắt) — xem compositor._lying_slot.
"""
from __future__ import annotations

import re

LIE_SPOTS: dict[str, dict[str, float]] = {
    "phong_ky_tuc_xa": {"x": 568, "y": 1780, "length": 940},           # nệm trải sàn góc trái
    "phong_ngu_tro": {"x": 780, "y": 1376, "length": 1000},            # giường sắt có màn, bên trái
    "nha_phong_khach": {"x": 1860, "y": 1222, "length": 1040},         # sofa gỗ giữa phòng
    "phong_khach_sofa_ke_sach": {"x": 2380, "y": 1745, "length": 1080},  # sofa xanh
    # lô 9 (chung cư)
    "phong_ngu_anh_cuoi": {"x": 1990, "y": 1290, "length": 1200},       # giường đôi
    "can_ho_2307": {"x": 2910, "y": 1400, "length": 820},               # sofa xám
    "phong_khach_penthouse_dem": {"x": 2000, "y": 1610, "length": 1500},  # sofa kem
}

BED_WORDS = re.compile(r"giường|nệm|đệm|sofa|so pha|ghế dài|ghế bành|chiếu|võng|\bbed\b|couch|mattress", re.I)
FLOOR_WORDS = re.compile(r"dưới đất|dưới sàn|trên sàn|sàn nhà|mặt đất|nền nhà|nền đất|vũng máu|\bfloor\b|\bground\b",
                         re.I)


def spot_for(location_id: str | None) -> dict[str, float] | None:
    if not location_id:
        return None
    return LIE_SPOTS.get(location_id.split("__", 1)[0])


def wants_bed(action: str, text: str) -> bool:
    """Nằm trên giường/sofa? Lời kể nói rõ thì theo lời kể; 'ngủ' mặc định trên giường; còn lại nằm sàn."""
    if FLOOR_WORDS.search(text or ""):
        return False
    if BED_WORDS.search(text or ""):
        return True
    return action == "sleep"
