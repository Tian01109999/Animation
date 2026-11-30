"""Đạo cụ trong cảnh: bàn + chai lọ / cốc đặt trên bàn (vector phẳng, cùng phong cách với ghế ở seats.py).

Shot.props = [ShotProp(kind="dining_table", items=["beer_bottle", "water_glass"]), ...]
  - kind là bàn  -> vẽ bàn, các vật trong `items` xếp đều trên mặt bàn.
  - kind là 1 vật (chai/cốc) -> đứng trên sàn tại vị trí đó.
  - Vị trí: `slot` (tên slot của bối cảnh) hoặc tự động: giữa hai người (thường là hai người ngồi đối diện),
    trước mặt người duy nhất trong cảnh, hoặc giữa khung.

Hệ toạ độ của mọi hàm vẽ: x = 0 ở giữa đồ vật, y hướng xuống, `floor` = mặt sàn (hoặc mặt bàn với vật đặt lên),
`u` = 1 đơn vị khi người cao 1000 đơn vị (giống seats.py). Đồ vật vẽ chính diện / nghiêng phẳng, không viền,
mảng màu + 1 dải sáng + 1 mảng tối như nhân vật cut-out.
"""
from __future__ import annotations

from typing import Callable

import skia

from .skutil import fill, oval, poly, rrect, shade, stroke

# ------------------------------------------------------------------ tiện ích


def _R(l, t, r, b) -> skia.Rect:
    return skia.Rect.MakeLTRB(l, t, r, b)


def _shadow(c, x0, x1, floor, u, a=0.22) -> None:
    p = fill("#000000", a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8 * u))
    c.drawOval(_R(x0, floor - 9 * u, x1, floor + 11 * u), p)


def _leg(c, x, y0, y1, w, col, splay=0.0) -> None:
    c.drawPath(poly([(x - w / 2, y0), (x + w / 2, y0), (x + w / 2 + splay, y1), (x - w / 2 + splay, y1)]), fill(col))


def _bottle_path(w, h, neck_w, neck_h, shoulder, y) -> skia.Path:
    """Chai đối xứng: thân (w × h-neck_h), vai cong `shoulder`, cổ (neck_w × neck_h). Đáy tại y."""
    body_top = y - (h - neck_h)
    p = skia.Path()
    p.moveTo(-w / 2, y - 4)
    p.lineTo(-w / 2, body_top + shoulder)
    p.cubicTo(-w / 2, body_top, -neck_w / 2, body_top + shoulder * 0.2, -neck_w / 2, body_top - shoulder * 0.15)
    p.lineTo(-neck_w / 2, y - h)
    p.lineTo(neck_w / 2, y - h)
    p.lineTo(neck_w / 2, body_top - shoulder * 0.15)
    p.cubicTo(neck_w / 2, body_top + shoulder * 0.2, w / 2, body_top, w / 2, body_top + shoulder)
    p.lineTo(w / 2, y - 4)
    p.quadTo(w / 2, y, w / 2 - 4, y)
    p.lineTo(-w / 2 + 4, y)
    p.quadTo(-w / 2, y, -w / 2, y - 4)
    p.close()
    return p


def _glass_tint(c, path, col, a=0.32) -> None:
    c.drawPath(path, fill(col, a))


def _hi(c, x, y0, y1, w, a=0.45) -> None:
    """Dải sáng dọc (phản chiếu)."""
    c.drawPath(rrect(x - w / 2, y0, x + w / 2, y1, w / 2), fill("#ffffff", a))


# ------------------------------------------------------------------ BÀN (trả về y mặt bàn)
def _table_top(c, w, top, th, col, u, lip=True) -> None:
    light, dark = shade(col, 0.16), shade(col, -0.22)
    c.drawPath(rrect(-w / 2, top, w / 2, top + th, 6 * u), fill(col))
    c.drawPath(rrect(-w / 2, top, w / 2, top + 8 * u, 4 * u), fill(light))          # mép trên bắt sáng
    if lip:
        c.drawRect(_R(-w / 2 + 6 * u, top + th - 7 * u, w / 2 - 6 * u, top + th), fill(dark))


def dining_table(c, floor, u, w, col="#8a5a34") -> float:
    """Bàn ăn gỗ chân thẳng."""
    top, th = floor - 430 * u, 30 * u
    dark = shade(col, -0.25)
    _shadow(c, -w / 2 - 20 * u, w / 2 + 20 * u, floor, u)
    for x in (-w / 2 + 70 * u, w / 2 - 70 * u):                                     # chân phía sau
        _leg(c, x, top + th, floor - 6 * u, 20 * u, shade(col, -0.38))
    c.drawRect(_R(-w / 2 + 22 * u, top + th, w / 2 - 22 * u, top + th + 46 * u), fill(dark))   # yếm bàn
    for x in (-w / 2 + 34 * u, w / 2 - 34 * u):                                     # chân phía trước
        _leg(c, x, top + th, floor, 28 * u, col)
        c.drawRect(_R(x - 14 * u, top + th, x - 8 * u, floor), fill(shade(col, 0.12)))
    _table_top(c, w, top, th, col, u)
    return top


def white_dining_table(c, floor, u, w) -> float:
    return dining_table(c, floor, u, w, "#e6e0d4")


def plastic_table(c, floor, u, w, col="#c8352e") -> float:
    """Bàn nhựa quán vỉa hè: mặt bàn dày bo tròn, chân choãi."""
    top, th = floor - 400 * u, 34 * u
    dark = shade(col, -0.28)
    _shadow(c, -w / 2 - 10 * u, w / 2 + 10 * u, floor, u)
    for sx in (-1, 1):
        x0 = sx * (w / 2 - 60 * u)
        c.drawPath(poly([(x0 - 22 * u, top + th), (x0 + 22 * u, top + th),
                         (x0 + sx * 48 * u + 16 * u, floor), (x0 + sx * 48 * u - 16 * u, floor)]), fill(dark))
        c.drawPath(poly([(x0 - 22 * u + sx * 8 * u, top + th), (x0 - 8 * u + sx * 8 * u, top + th),
                         (x0 + sx * 48 * u - 2 * u, floor), (x0 + sx * 48 * u - 14 * u, floor)]), fill(col, 0.55))
    c.drawPath(rrect(-w / 2, top, w / 2, top + th, 16 * u), fill(col))
    c.drawPath(rrect(-w / 2 + 6 * u, top + 3 * u, w / 2 - 6 * u, top + 11 * u, 4 * u), fill(shade(col, 0.3), 0.8))
    return top


def plastic_table_blue(c, floor, u, w) -> float:
    return plastic_table(c, floor, u, w, "#3a78c2")


def coffee_table(c, floor, u, w, col="#6a4426") -> float:
    """Bàn trà thấp trong phòng khách (có kệ dưới)."""
    top, th = floor - 250 * u, 28 * u
    dark = shade(col, -0.25)
    _shadow(c, -w / 2 - 10 * u, w / 2 + 10 * u, floor, u)
    for x in (-w / 2 + 30 * u, w / 2 - 30 * u):
        _leg(c, x, top + th, floor, 26 * u, dark)
    c.drawPath(rrect(-w / 2 + 30 * u, floor - 80 * u, w / 2 - 30 * u, floor - 62 * u, 4 * u), fill(dark))   # kệ dưới
    _table_top(c, w, top, th, col, u)
    return top


def office_desk(c, floor, u, w, col="#b8a17e", body="#5d6470") -> float:
    """Bàn làm việc: mặt gỗ sáng, hộc tủ kéo một bên, chân sắt bên kia."""
    top, th = floor - 440 * u, 26 * u
    _shadow(c, -w / 2 - 10 * u, w / 2 + 10 * u, floor, u)
    cab_w = min(170 * u, w * 0.38)
    c.drawPath(rrect(w / 2 - cab_w - 10 * u, top + th, w / 2 - 10 * u, floor, 4 * u), fill(body))
    for k in range(3):                                                              # 3 ngăn kéo
        y0 = top + th + 14 * u + k * (floor - top - th - 20 * u) / 3
        y1 = y0 + (floor - top - th - 20 * u) / 3 - 14 * u
        c.drawPath(rrect(w / 2 - cab_w, y0, w / 2 - 20 * u, y1, 4 * u), fill(shade(body, 0.12)))
        c.drawPath(rrect(w / 2 - cab_w / 2 - 34 * u, (y0 + y1) / 2 - 5 * u, w / 2 - cab_w / 2 + 14 * u,
                         (y0 + y1) / 2 + 5 * u, 4 * u), fill(shade(body, -0.35)))
    _leg(c, -w / 2 + 30 * u, top + th, floor, 22 * u, shade(body, -0.15))
    c.drawPath(rrect(-w / 2 + 20 * u, top + th, w / 2 - cab_w - 10 * u, top + th + 90 * u, 3 * u),
               fill(shade(body, -0.3), 0.85))                                       # tấm chắn chân
    _table_top(c, w, top, th, col, u)
    return top


def metal_table(c, floor, u, w, col="#8d939b") -> float:
    """Bàn sắt phòng thẩm vấn / bệnh viện: mặt xám, khung chân mảnh."""
    top, th = floor - 430 * u, 22 * u
    dark = shade(col, -0.35)
    _shadow(c, -w / 2 - 10 * u, w / 2 + 10 * u, floor, u)
    for x in (-w / 2 + 26 * u, w / 2 - 26 * u):
        _leg(c, x, top + th, floor, 16 * u, dark)
    c.drawLine(-w / 2 + 26 * u, floor - 110 * u, w / 2 - 26 * u, floor - 110 * u, stroke(dark, 8 * u))
    _table_top(c, w, top, th, col, u, lip=False)
    return top


def round_cafe_table(c, floor, u, w, col="#2f3238") -> float:
    """Bàn cà phê tròn một chân trụ (mặt bàn nhìn nghiêng thành dải mỏng)."""
    top, th = floor - 430 * u, 20 * u
    _shadow(c, -w * 0.3, w * 0.3, floor, u)
    c.drawPath(oval(0, floor - 8 * u, w * 0.24, 12 * u), fill(shade(col, -0.2)))   # đế
    _leg(c, 0, top + th, floor - 8 * u, 30 * u, col)
    c.drawRect(_R(-6 * u, top + th, -1 * u, floor - 10 * u), fill(shade(col, 0.25)))
    c.drawPath(rrect(-w / 2, top, w / 2, top + th, th / 2), fill(shade(col, 0.1)))
    c.drawPath(rrect(-w / 2 + 6 * u, top + 2 * u, w / 2 - 6 * u, top + 7 * u, 3 * u), fill(shade(col, 0.4), 0.8))
    return top


def low_tray_table(c, floor, u, w, col="#7a5032") -> float:
    """Mâm / chiếu thấp ngồi bệt kiểu Việt (bàn gỗ thấp chân ngắn)."""
    top, th = floor - 120 * u, 24 * u
    _shadow(c, -w / 2 - 10 * u, w / 2 + 10 * u, floor, u)
    for x in (-w / 2 + 30 * u, w / 2 - 30 * u):
        c.drawPath(rrect(x - 16 * u, top + th, x + 16 * u, floor, 6 * u), fill(shade(col, -0.25)))
    _table_top(c, w, top, th, col, u)
    return top


# ------------------------------------------------------------------ CHAI LỌ (đáy tại y)
def beer_bottle(c, y, u, col="#6b3a12") -> float:
    w, h = 40 * u, 140 * u
    p = _bottle_path(w, h, 15 * u, 52 * u, 26 * u, y)
    c.drawPath(p, fill(col, 0.92))
    c.drawPath(rrect(-w / 2, y - 66 * u, w / 2, y - 30 * u, 3 * u), fill("#efe6cf"))      # nhãn
    c.drawPath(rrect(-w / 2 + 6 * u, y - 60 * u, w / 2 - 6 * u, y - 52 * u, 2 * u), fill("#c8352e"))
    c.drawPath(rrect(-9 * u, y - h - 6 * u, 9 * u, y - h + 6 * u, 3 * u), fill("#c9a640"))   # nắp
    _hi(c, -w / 2 + 9 * u, y - 100 * u, y - 72 * u, 5 * u, 0.4)
    _hi(c, -w / 2 + 9 * u, y - 26 * u, y - 8 * u, 5 * u, 0.3)
    return w


def green_bottle(c, y, u) -> float:
    """Chai thủy tinh xanh lá (rượu / soju)."""
    w, h = 38 * u, 128 * u
    p = _bottle_path(w, h, 16 * u, 40 * u, 24 * u, y)
    c.drawPath(p, fill("#2f7a4a", 0.88))
    c.drawPath(rrect(-w / 2, y - 62 * u, w / 2, y - 28 * u, 3 * u), fill("#e9efe6"))
    c.drawPath(rrect(-w / 2 + 6 * u, y - 52 * u, w / 2 - 6 * u, y - 46 * u, 2 * u), fill("#2f7a4a"))
    c.drawPath(rrect(-9 * u, y - h - 10 * u, 9 * u, y - h + 4 * u, 3 * u), fill("#3c8c56"))
    _hi(c, -w / 2 + 9 * u, y - 96 * u, y - 68 * u, 5 * u, 0.4)
    return w


def wine_bottle(c, y, u) -> float:
    w, h = 44 * u, 175 * u
    p = _bottle_path(w, h, 15 * u, 62 * u, 34 * u, y)
    c.drawPath(p, fill("#3a1420", 0.95))
    c.drawPath(rrect(-w / 2, y - 76 * u, w / 2, y - 26 * u, 3 * u), fill("#efe6cf"))
    c.drawPath(rrect(-w / 2 + 8 * u, y - 60 * u, w / 2 - 8 * u, y - 52 * u, 2 * u), fill("#8a1e2c"))
    c.drawPath(rrect(-9 * u, y - h - 4 * u, 9 * u, y - h + 26 * u, 3 * u), fill("#8a1e2c"))   # màng bọc cổ
    _hi(c, -w / 2 + 10 * u, y - 120 * u, y - 84 * u, 5 * u, 0.35)
    return w


def water_bottle(c, y, u) -> float:
    """Chai nước suối nhựa trong, nắp xanh."""
    w, h = 40 * u, 132 * u
    p = _bottle_path(w, h, 20 * u, 22 * u, 20 * u, y)
    _glass_tint(c, p, "#bfe3f2", 0.55)
    c.drawRect(_R(-w / 2, y - 92 * u, w / 2, y), fill("#8fcbe6", 0.35))              # nước
    for k in range(3):                                                              # gờ nhựa
        yy = y - (20 + k * 22) * u
        c.drawLine(-w / 2 + 3 * u, yy, w / 2 - 3 * u, yy, stroke("#ffffff", 2.5 * u, 0.5))
    c.drawPath(rrect(-w / 2, y - 84 * u, w / 2, y - 60 * u, 2 * u), fill("#2b6fb3"))      # nhãn
    c.drawPath(rrect(-11 * u, y - h - 12 * u, 11 * u, y - h + 2 * u, 3 * u), fill("#2b6fb3"))
    _hi(c, -w / 2 + 8 * u, y - 110 * u, y - 96 * u, 5 * u, 0.55)
    return w


def soy_sauce(c, y, u) -> float:
    """Chai nước tương / nước mắm nhỏ, nắp đỏ."""
    w, h = 30 * u, 92 * u
    p = _bottle_path(w, h, 13 * u, 22 * u, 18 * u, y)
    c.drawPath(p, fill("#3a2416", 0.92))
    c.drawPath(rrect(-w / 2, y - 48 * u, w / 2, y - 22 * u, 2 * u), fill("#f1d27a"))
    c.drawPath(rrect(-9 * u, y - h - 12 * u, 9 * u, y - h + 2 * u, 3 * u), fill("#c8352e"))
    _hi(c, -w / 2 + 7 * u, y - 68 * u, y - 54 * u, 4 * u, 0.4)
    return w


def medicine_bottle(c, y, u) -> float:
    """Lọ thuốc nhựa cam nắp trắng."""
    w, h = 32 * u, 52 * u
    body = rrect(-w / 2, y - h + 12 * u, w / 2, y, 5 * u)
    c.drawPath(body, fill("#e08a2c", 0.9))
    c.drawPath(rrect(-w / 2 + 2 * u, y - h + 22 * u, w / 2 - 2 * u, y - 10 * u, 2 * u), fill("#ffffff"))
    c.drawPath(rrect(-w / 2 + 6 * u, y - h + 30 * u, w / 2 - 10 * u, y - h + 34 * u, 1 * u), fill("#8a8f98"))
    c.drawPath(rrect(-w / 2 - 2 * u, y - h, w / 2 + 2 * u, y - h + 13 * u, 3 * u), fill("#f4f2ec"))
    return w


def glass_jar(c, y, u) -> float:
    """Hũ thủy tinh nắp vặn (dưa / mứt / kẹo)."""
    w, h = 62 * u, 84 * u
    body = rrect(-w / 2, y - h + 14 * u, w / 2, y, 12 * u)
    _glass_tint(c, body, "#d9eef2", 0.5)
    c.drawPath(rrect(-w / 2 + 4 * u, y - h * 0.62, w / 2 - 4 * u, y - 3 * u, 9 * u), fill("#c9a03a", 0.8))  # đồ bên trong
    for i in range(5):
        c.drawCircle(-w / 2 + (12 + i * 10) * u, y - h * 0.45 + (i % 2) * 8 * u, 6 * u, fill("#a87c22", 0.8))
    c.drawPath(rrect(-w / 2 - 2 * u, y - h, w / 2 + 2 * u, y - h + 16 * u, 4 * u), fill("#c8352e"))
    _hi(c, -w / 2 + 9 * u, y - h + 22 * u, y - 12 * u, 6 * u, 0.5)
    return w


# ------------------------------------------------------------------ CỐC / LY
def mug(c, y, u, col="#f2efe8") -> float:
    """Cốc sứ có quai."""
    w, h = 54 * u, 62 * u
    c.drawPath(oval(w / 2 + 2 * u, y - h * 0.52, 15 * u, 19 * u), stroke(shade(col, -0.15), 8 * u))
    c.drawPath(rrect(-w / 2, y - h, w / 2, y, 8 * u), fill(col))
    c.drawRect(_R(w / 2 - 12 * u, y - h + 6 * u, w / 2, y - 4 * u), fill(shade(col, -0.12)))
    c.drawPath(rrect(-w / 2, y - h, w / 2, y - h + 7 * u, 3 * u), fill(shade(col, -0.3)))   # miệng cốc (bóng trong)
    return w + 18 * u


def red_mug(c, y, u) -> float:
    return mug(c, y, u, "#c8463a")


def water_glass(c, y, u) -> float:
    """Ly thủy tinh nước lọc."""
    w, h = 44 * u, 72 * u
    p = poly([(-w / 2, y - h), (w / 2, y - h), (w / 2 - 5 * u, y), (-w / 2 + 5 * u, y)])
    _glass_tint(c, p, "#dbeff6", 0.45)
    c.drawPath(poly([(-w / 2 + 2 * u, y - h * 0.62), (w / 2 - 2 * u, y - h * 0.62), (w / 2 - 6 * u, y - 3 * u),
                     (-w / 2 + 6 * u, y - 3 * u)]), fill("#9fd3ea", 0.45))
    c.drawLine(-w / 2, y - h, w / 2, y - h, stroke("#ffffff", 3 * u, 0.75))
    c.drawRect(_R(-w / 2 + 5 * u, y - 7 * u, w / 2 - 5 * u, y), fill("#ffffff", 0.35))
    _hi(c, -w / 2 + 9 * u, y - h + 8 * u, y - 14 * u, 5 * u, 0.5)
    return w


def beer_glass(c, y, u) -> float:
    """Cốc bia vàng có bọt (kiểu bia hơi)."""
    w, h = 50 * u, 84 * u
    p = poly([(-w / 2, y - h), (w / 2, y - h), (w / 2 - 6 * u, y), (-w / 2 + 6 * u, y)])
    _glass_tint(c, p, "#e8f2f4", 0.4)
    c.drawPath(poly([(-w / 2 + 2 * u, y - h + 16 * u), (w / 2 - 2 * u, y - h + 16 * u), (w / 2 - 7 * u, y - 3 * u),
                     (-w / 2 + 7 * u, y - 3 * u)]), fill("#e8a92e", 0.88))
    c.drawPath(rrect(-w / 2 - 2 * u, y - h - 6 * u, w / 2 + 2 * u, y - h + 20 * u, 10 * u), fill("#fbf6e8"))
    for i in range(4):
        c.drawCircle(-12 * u + i * 9 * u, y - 30 * u - (i % 2) * 16 * u, 2.5 * u, fill("#ffffff", 0.6))
    _hi(c, -w / 2 + 10 * u, y - h + 24 * u, y - 12 * u, 5 * u, 0.4)
    return w


def wine_glass(c, y, u) -> float:
    w = 46 * u
    bowl = skia.Path()
    bowl.moveTo(-w / 2, y - 112 * u)
    bowl.lineTo(w / 2, y - 112 * u)
    bowl.cubicTo(w / 2, y - 70 * u, 14 * u, y - 58 * u, 0, y - 58 * u)
    bowl.cubicTo(-14 * u, y - 58 * u, -w / 2, y - 70 * u, -w / 2, y - 112 * u)
    bowl.close()
    _glass_tint(c, bowl, "#e6f1f4", 0.45)
    wine = skia.Path()
    wine.moveTo(-w / 2 + 2 * u, y - 86 * u)
    wine.lineTo(w / 2 - 2 * u, y - 86 * u)
    wine.cubicTo(w / 2 - 4 * u, y - 68 * u, 12 * u, y - 61 * u, 0, y - 61 * u)
    wine.cubicTo(-12 * u, y - 61 * u, -w / 2 + 4 * u, y - 68 * u, -w / 2 + 2 * u, y - 86 * u)
    wine.close()
    c.drawPath(wine, fill("#8a1e2c", 0.9))
    c.drawRect(_R(-3 * u, y - 60 * u, 3 * u, y - 6 * u), fill("#dbe8ec", 0.8))
    c.drawPath(oval(0, y - 4 * u, 22 * u, 5 * u), fill("#dbe8ec", 0.85))
    _hi(c, -w / 2 + 9 * u, y - 108 * u, y - 90 * u, 4 * u, 0.55)
    return w


def tea_cup(c, y, u) -> float:
    """Chén trà nhỏ (không quai) kiểu Việt."""
    w, h = 40 * u, 30 * u
    p = skia.Path()
    p.moveTo(-w / 2, y - h)
    p.lineTo(w / 2, y - h)
    p.cubicTo(w / 2, y - 8 * u, 10 * u, y, 0, y)
    p.cubicTo(-10 * u, y, -w / 2, y - 8 * u, -w / 2, y - h)
    p.close()
    c.drawPath(p, fill("#f4f1ea"))
    c.drawLine(-w / 2 + 4 * u, y - h + 9 * u, w / 2 - 4 * u, y - h + 9 * u, stroke("#2f5f9a", 3 * u))
    c.drawPath(rrect(-w / 2, y - h, w / 2, y - h + 5 * u, 2 * u), fill("#c79b4c"))    # nước trà
    return w


def teapot(c, y, u) -> float:
    """Ấm trà sứ trắng hoa xanh."""
    w, h = 84 * u, 70 * u
    c.drawPath(oval(w / 2 + 6 * u, y - h * 0.5, 14 * u, 18 * u), stroke("#e6e2d8", 7 * u))      # quai
    spout = poly([(-w / 2 + 6 * u, y - h * 0.45), (-w / 2 - 22 * u, y - h * 0.9), (-w / 2 - 14 * u, y - h * 0.95),
                  (-w / 2 + 10 * u, y - h * 0.7)])
    c.drawPath(spout, fill("#ece8de"))
    c.drawPath(oval(0, y - h * 0.42, w / 2, h * 0.42), fill("#f4f1ea"))
    c.drawPath(oval(0, y - h * 0.84, w * 0.26, 7 * u), fill("#e2ddd2"))
    c.drawCircle(0, y - h * 0.94, 6 * u, fill("#2f5f9a"))
    for x in (-18, 0, 18):
        c.drawCircle(x * u, y - h * 0.42, 5 * u, fill("#2f5f9a", 0.85))
    return w + 30 * u


def paper_cup(c, y, u) -> float:
    """Ly cà phê giấy mang đi (nắp + đai)."""
    w, h = 46 * u, 82 * u
    c.drawPath(poly([(-w / 2, y - h + 10 * u), (w / 2, y - h + 10 * u), (w / 2 - 7 * u, y), (-w / 2 + 7 * u, y)]),
               fill("#f2ede3"))
    c.drawPath(poly([(-w / 2 + 2 * u, y - 58 * u), (w / 2 - 2 * u, y - 58 * u), (w / 2 - 5 * u, y - 22 * u),
                     (-w / 2 + 5 * u, y - 22 * u)]), fill("#9a6a40"))                           # đai giấy
    c.drawPath(rrect(-w / 2 - 3 * u, y - h, w / 2 + 3 * u, y - h + 12 * u, 4 * u), fill("#3a3d44"))   # nắp
    return w


def plastic_cup(c, y, u) -> float:
    """Ly nhựa trà đá / trà sữa có đá viên."""
    w, h = 46 * u, 80 * u
    p = poly([(-w / 2, y - h), (w / 2, y - h), (w / 2 - 6 * u, y), (-w / 2 + 6 * u, y)])
    _glass_tint(c, p, "#eef6f6", 0.4)
    c.drawPath(poly([(-w / 2 + 2 * u, y - h + 14 * u), (w / 2 - 2 * u, y - h + 14 * u), (w / 2 - 7 * u, y - 3 * u),
                     (-w / 2 + 7 * u, y - 3 * u)]), fill("#b77a3a", 0.75))
    for i, (dx, dy) in enumerate(((-10, 22), (8, 30), (-4, 44), (11, 52))):
        c.drawPath(rrect((dx - 7) * u, y - h + dy * u, (dx + 7) * u, y - h + (dy + 12) * u, 3 * u), fill("#ffffff", 0.55))
    c.drawLine(-w / 2, y - h, w / 2, y - h, stroke("#ffffff", 3 * u, 0.7))
    return w


# ------------------------------------------------------------------ đăng ký
# bàn: (hàm vẽ, chiều rộng mặc định u)
TABLES: dict[str, tuple[Callable, float]] = {
    "dining_table": (dining_table, 560), "white_dining_table": (white_dining_table, 560),
    "plastic_table": (plastic_table, 440), "plastic_table_blue": (plastic_table_blue, 440),
    "coffee_table": (coffee_table, 520), "office_desk": (office_desk, 600), "metal_table": (metal_table, 520),
    "round_cafe_table": (round_cafe_table, 300), "low_tray_table": (low_tray_table, 480),
}
ITEMS: dict[str, Callable] = {
    "beer_bottle": beer_bottle, "green_bottle": green_bottle, "wine_bottle": wine_bottle,
    "water_bottle": water_bottle, "soy_sauce": soy_sauce, "medicine_bottle": medicine_bottle, "glass_jar": glass_jar,
    "mug": mug, "red_mug": red_mug, "water_glass": water_glass, "beer_glass": beer_glass, "wine_glass": wine_glass,
    "tea_cup": tea_cup, "teapot": teapot, "paper_cup": paper_cup, "plastic_cup": plastic_cup,
}
NAMES_VI = {
    "dining_table": "bàn ăn gỗ", "white_dining_table": "bàn ăn trắng", "plastic_table": "bàn nhựa đỏ quán vỉa hè",
    "plastic_table_blue": "bàn nhựa xanh", "coffee_table": "bàn trà phòng khách", "office_desk": "bàn làm việc",
    "metal_table": "bàn sắt (thẩm vấn / bệnh viện)", "round_cafe_table": "bàn cà phê tròn",
    "low_tray_table": "mâm gỗ thấp ngồi bệt",
    "beer_bottle": "chai bia nâu", "green_bottle": "chai thủy tinh xanh (rượu/soju)", "wine_bottle": "chai rượu vang",
    "water_bottle": "chai nước suối", "soy_sauce": "chai nước tương/nước mắm", "medicine_bottle": "lọ thuốc",
    "glass_jar": "hũ thủy tinh", "mug": "cốc sứ trắng", "red_mug": "cốc sứ đỏ", "water_glass": "ly nước",
    "beer_glass": "cốc bia hơi", "wine_glass": "ly rượu vang", "tea_cup": "chén trà", "teapot": "ấm trà",
    "paper_cup": "ly cà phê giấy", "plastic_cup": "ly nhựa trà đá",
}
ALIASES = {
    "table": "dining_table", "ban": "dining_table", "ban_an": "dining_table", "desk": "office_desk",
    "street_table": "plastic_table", "interrogation_table": "metal_table", "cafe_table": "round_cafe_table",
    "bottle": "water_bottle", "beer": "beer_bottle", "wine": "wine_bottle", "soju": "green_bottle",
    "jar": "glass_jar", "pill_bottle": "medicine_bottle", "pills": "medicine_bottle", "cup": "mug",
    "coffee": "paper_cup", "coffee_cup": "paper_cup", "glass": "water_glass", "tea": "tea_cup",
    "iced_tea": "plastic_cup", "fish_sauce": "soy_sauce",
}
MAX_ITEMS = 6


def resolve(name: str | None) -> str | None:
    """Tên chuẩn của bàn / vật từ tên tự do; không biết -> None."""
    if not name:
        return None
    n = str(name).strip().lower().replace(" ", "_").replace("-", "_")
    n = ALIASES.get(n, n)
    return n if n in TABLES or n in ITEMS else None


def is_table(kind: str) -> bool:
    return kind in TABLES


def draw_prop(c: skia.Canvas, kind: str, x: float, floor: float, u: float, items=(), width: float | None = None) -> None:
    """Vẽ 1 đạo cụ tại (x, floor) — toạ độ bối cảnh; u = px cho 1 đơn vị người-cao-1000."""
    c.save()
    c.translate(x, 0)
    if kind in TABLES:
        fn, w0 = TABLES[kind]
        w = width if width else w0 * u
        top = fn(c, floor, u, w)
        names = [i for i in items if i in ITEMS][:MAX_ITEMS]
        if names:
            inner = w * (0.36 if kind == "round_cafe_table" else 0.78)
            step = inner / len(names)
            for i, name in enumerate(names):
                xx = -inner / 2 + step * (i + 0.5)
                c.save()
                c.translate(xx, 0)
                ITEMS[name](c, top + 2 * u, u)
                c.restore()
    elif kind in ITEMS:
        _shadow(c, -30 * u, 30 * u, floor, u, 0.18)
        ITEMS[kind](c, floor, u)
    c.restore()


def table_height(kind: str) -> float:
    """Độ cao mặt bàn (đơn vị u) — để đặt bàn trước người ngồi."""
    return {"coffee_table": 250, "low_tray_table": 120, "plastic_table": 400, "plastic_table_blue": 400,
            "office_desk": 440}.get(kind, 430)


def render_preview(kinds, w: int = 1800, h: int = 900) -> skia.Image:
    """Tờ duyệt: mỗi bàn kèm vài vật; hàng dưới là mọi vật đứng riêng."""
    s = skia.Surface(w, h)
    c = s.getCanvas()
    c.clear(skia.Color4f(0.93, 0.92, 0.89, 1).toColor())
    u = 0.55
    tables = [k for k in kinds if k in TABLES]
    items = [k for k in kinds if k in ITEMS]
    if tables:
        step = w / len(tables)
        for i, k in enumerate(tables):
            draw_prop(c, k, step * (i + 0.5), h * 0.48, u * 0.6, items[i % len(items):][:3] if items else [],
                      width=min(TABLES[k][1] * u * 0.6, step * 0.9))
    if items:
        step = w / len(items)
        for i, k in enumerate(items):
            draw_prop(c, k, step * (i + 0.5), h * 0.92, u * 1.6)
    return s.makeImageSnapshot()
