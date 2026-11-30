"""Batch-10 library locations (provenance 'procedural_library'): rural river country for ghost stories —
a wide countryside river, a village cemetery, a village river landing with a wooden jetty and tied sampans, and a
sampan floating mid-river (characters stand / sit IN the boat: slots carry clip_bottom at the gunwale).

Flat side-view vector drawings in skia (original, no tracing), same look as earlier batches: soft gradients,
no outlines, flat silhouettes for far layers, glow() for light sources. No baked text.

Every scene has four lighting variants: day / dusk / night / fog (night = moon + stars, fog = thick low mist).
Registered into locgen.LIBRARY_SCENES / LIBRARY_TAGS at the end of locgen (like batches 5, 7, 8 and 9).
"""
from __future__ import annotations

import math
import random

import skia

from .locgen import H, W, Scene, _R, _moon, _vignette, glow, lin_paint, new_surface, rad_paint
from .skutil import fill, oval, poly, rrect, shade, stroke

# =================================================================== palettes per lighting
SKY = {
    "day": (["#9db4c6", "#c6d3da", "#e4e0d2"], [0, 0.6, 1]),
    "dusk": (["#26285a", "#6e4c7c", "#d98e7c", "#f2c08a"], [0, 0.42, 0.78, 1]),
    "night": (["#060a17", "#0f1932", "#1b2947"], [0, 0.55, 1]),
    "fog": (["#a6a8a5", "#c2c1ba", "#d4d0c5"], [0, 0.55, 1]),
}
FAR = {"day": "#5c7456", "dusk": "#3a2d4a", "night": "#0c1323", "fog": "#9b9d97"}
FAR2 = {"day": "#728a66", "dusk": "#54405e", "night": "#141e33", "fog": "#aeafa8"}
WATER = {"day": ["#90a8a8", "#66807f"], "dusk": ["#94708a", "#3a3150"], "night": ["#15223c", "#080d1a"],
         "fog": ["#b9b9b1", "#94948c"]}
GROUND = {"day": "#7d6c4c", "dusk": "#4c3c40", "night": "#1d2231", "fog": "#8c867a"}
GRASS = {"day": "#5e7a3e", "dusk": "#3e3a44", "night": "#152030", "fog": "#7c8270"}
WOOD = {"day": "#7a5a3c", "dusk": "#5a4040", "night": "#2c2a34", "fog": "#7a6e60"}
LIT = {"day": False, "dusk": True, "night": True, "fog": False}


def _t(tod: str) -> str:
    return tod if tod in SKY else "night"


# =================================================================== shared pieces
def _sky(c, tod, hz) -> None:
    cols, pos = SKY[tod]
    c.drawRect(_R(0, 0, W, hz + 40), lin_paint((0, 0), (0, hz + 40), cols, pos))
    if tod == "night":
        rng = random.Random(31)
        for _ in range(170):
            c.drawCircle(rng.uniform(0, W), rng.uniform(0, hz * 0.8), rng.uniform(1.5, 4.2),
                         fill("#ffffff", rng.uniform(0.25, 0.9)))
        _moon(c, 2950, 300, 70)
    elif tod == "dusk":
        glow(c, 1150, hz - 30, 900, "#ffb27a", 0.55)
        c.drawCircle(1150, hz - 70, 95, fill("#ffd9a0", 0.9))
        for k, (y, w) in enumerate(((330, 900), (470, 1300), (600, 700))):
            c.drawPath(rrect(400 + k * 900, y, 400 + k * 900 + w, y + 34, 17), fill("#f3b39a", 0.45))
    elif tod == "day":
        for k, (x, y, w) in enumerate(((500, 260, 700), (1900, 180, 900), (3000, 320, 600))):
            p = fill("#ffffff", 0.55)
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
            c.drawPath(oval(x, y, w / 2, 70), p)


def _blur_fill(col, a, sigma) -> skia.Paint:
    p = fill(col, a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    return p


def _mist(c, y, h, a, col="#e8e6dc", seed=3, n=9) -> None:
    rng = random.Random(seed)
    for _ in range(n):
        x = rng.uniform(-200, W + 200)
        c.drawPath(oval(x, y + rng.uniform(-h * 0.3, h * 0.3), rng.uniform(500, 1100), h * rng.uniform(0.5, 0.9)),
                   _blur_fill(col, a * rng.uniform(0.6, 1.0), h * 0.45))


def _coconut(c, x, gy, h, col, lean=0.08) -> None:
    """Cây dừa: thân cong + tàu lá rủ."""
    tx, ty = x + h * lean, gy - h
    trunk = skia.Path()
    trunk.moveTo(x - h * 0.022, gy)
    trunk.quadTo(x + h * lean * 0.2, gy - h * 0.55, tx - h * 0.012, ty)
    trunk.lineTo(tx + h * 0.012, ty)
    trunk.quadTo(x + h * lean * 0.2 + h * 0.03, gy - h * 0.55, x + h * 0.022, gy)
    trunk.close()
    c.drawPath(trunk, fill(shade(col, 0.06)))
    for k in range(9):
        a = math.radians(-170 + k * 40 + (k % 2) * 8)
        L = h * (0.34 if k % 3 else 0.28)
        ex, ey = tx + math.cos(a) * L, ty + math.sin(a) * L * 0.55 + L * 0.42
        p = skia.Path()
        p.moveTo(tx, ty)
        p.quadTo(tx + math.cos(a) * L * 0.6, ty + math.sin(a) * L * 0.6 - L * 0.12, ex, ey)
        c.drawPath(p, stroke(col, max(5.0, h * 0.022)))
        for j in range(1, 8):
            f = j / 8
            px_ = tx + (ex - tx) * f
            py_ = ty + (ey - ty) * f - L * 0.12 * math.sin(f * math.pi)
            ll = L * 0.16 * (1 - f * 0.5)
            c.drawLine(px_, py_, px_ + ll * 0.35, py_ + ll, stroke(col, max(3.0, h * 0.01)))
            c.drawLine(px_, py_, px_ - ll * 0.35, py_ + ll, stroke(col, max(3.0, h * 0.01)))
    c.drawCircle(tx, ty + h * 0.02, h * 0.03, fill(shade(col, -0.15)))


def _bamboo(c, x, gy, h, col, n=7, seed=5) -> None:
    """Bụi tre: nhiều thân mảnh cong, đốt ngang, chùm lá nhọn."""
    rng = random.Random(seed)
    for _ in range(n):
        bx = x + rng.uniform(-h * 0.12, h * 0.12)
        hh = h * rng.uniform(0.75, 1.05)
        bend = rng.uniform(-0.25, 0.25) * h
        p = skia.Path()
        p.moveTo(bx, gy)
        p.quadTo(bx + bend * 0.2, gy - hh * 0.6, bx + bend, gy - hh)
        c.drawPath(p, stroke(col, max(4.0, h * 0.012)))
        for k in range(1, 6):
            f = k / 6
            yy = gy - hh * f
            xx = bx + bend * f * f
            c.drawLine(xx - h * 0.008, yy, xx + h * 0.008, yy, stroke(shade(col, 0.2), max(3.0, h * 0.006)))
        tip_x, tip_y = bx + bend, gy - hh
        for k in range(14):
            a = rng.uniform(0, math.tau)
            r = rng.uniform(0.05, 0.16) * h
            lx, ly = tip_x + math.cos(a) * r * 0.9 + bend * 0.1, tip_y + abs(math.sin(a)) * r * 0.9
            leaf = poly([(lx, ly), (lx + h * 0.05, ly + h * 0.012), (lx + h * 0.1, ly + h * 0.03), (lx + h * 0.05, ly + h * 0.025)])
            c.save()
            c.rotate(rng.uniform(-40, 60), lx, ly)
            c.drawPath(leaf, fill(col))
            c.restore()


def _treeline(c, hz, col, seed=1, top=None) -> None:
    """Rặng cây xa: dải vòm tròn sát chân trời."""
    rng = random.Random(seed)
    top = top if top is not None else hz - 160
    c.drawRect(_R(0, top + 60, W, hz + 8), fill(col))
    x = -60
    while x < W + 60:
        r = rng.uniform(60, 150)
        c.drawCircle(x, top + 80 - rng.uniform(0, 70), r, fill(col))
        x += r * rng.uniform(0.9, 1.4)


def _stilt_hut(c, x, base, w, col, lit=False) -> None:
    h = w * 0.55
    c.drawRect(_R(x, base - h, x + w, base - w * 0.12), fill(col))
    c.drawPath(poly([(x - w * 0.12, base - h), (x + w / 2, base - h - w * 0.42), (x + w * 1.12, base - h)]),
               fill(shade(col, -0.1)))
    for k in range(5):
        px_ = x + w * (0.06 + k * 0.22)
        c.drawRect(_R(px_ - 4, base - w * 0.12, px_ + 4, base + w * 0.05), fill(col))
    if lit:
        c.drawRect(_R(x + w * 0.4, base - h * 0.75, x + w * 0.58, base - h * 0.42), fill("#ffd58a"))
        glow(c, x + w * 0.49, base - h * 0.58, w * 0.9, "#ffc870", 0.35)


def _water(c, top, bottom, tod, seed=4, refl_x=None, sky_refl=True) -> None:
    c0, c1 = WATER[tod]
    c.drawRect(_R(0, top, W, bottom), lin_paint((0, top), (0, bottom), [c0, c1]))
    rng = random.Random(seed)
    hi = {"day": "#d8e4e2", "dusk": "#f2c49a", "night": "#8aa0c8", "fog": "#e2e0d6"}[tod]
    for _ in range(150):
        y = rng.uniform(top + 8, bottom)
        f = (y - top) / max(1.0, bottom - top)
        w = rng.uniform(40, 160) * (0.5 + f)
        x = rng.uniform(-100, W)
        c.drawLine(x, y, x + w, y, stroke(hi, 2.5 + 3 * f, rng.uniform(0.18, 0.45)))
    if refl_x is not None and tod in ("night", "dusk"):          # vệt trăng / mặt trời trên mặt nước
        col = "#f4ecd0" if tod == "night" else "#ffd29a"
        for k in range(26):
            y = top + 14 + k * (bottom - top - 20) / 26
            w = 40 + k * 9 + rng.uniform(-14, 14)
            c.drawLine(refl_x - w / 2, y, refl_x + w / 2, y, stroke(col, 5, 0.55 * (1 - k / 30)))


def _hyacinth(c, x, y, s, tod) -> None:
    """Cụm lục bình trôi: lá tròn bóng + vài bông tím."""
    leaf = {"day": "#4f7a3a", "dusk": "#3c4a3c", "night": "#16263a", "fog": "#7c8a72"}[tod]
    c.drawPath(oval(x, y + 6 * s, 120 * s, 16 * s), fill("#000000", 0.18))
    for k, (dx, dy, r) in enumerate(((-70, -6, 34), (-30, -24, 40), (20, -14, 38), (64, -4, 30), (-6, 2, 30))):
        c.drawPath(oval(x + dx * s, y + dy * s, r * s, r * 0.7 * s), fill(shade(leaf, 0.08 * (k % 2))))
    if tod != "night":
        for dx in (-20, 4):
            c.drawCircle(x + dx * s, y - 52 * s, 11 * s, fill("#9a7ac8"))
            c.drawCircle(x + dx * s + 9 * s, y - 60 * s, 9 * s, fill("#b498dc"))


def _grass(c, l, r, y0, y1, n, seed, col, a=0.85) -> None:
    rng = random.Random(seed)
    for _ in range(n):
        x, y = rng.uniform(l, r), rng.uniform(y0, y1)
        h = rng.uniform(26, 80) * (0.6 + (y - y0) / max(1, y1 - y0))
        for d in (-0.4, 0.0, 0.35):
            c.drawLine(x, y, x + h * d, y - h, stroke(col, max(2.0, h * 0.06), a))


def _reeds(c, l, r, base, h, col, seed=2) -> None:
    rng = random.Random(seed)
    x = l
    while x < r:
        hh = h * rng.uniform(0.6, 1.1)
        bend = rng.uniform(-0.18, 0.18) * hh
        p = skia.Path()
        p.moveTo(x, base)
        p.quadTo(x + bend * 0.3, base - hh * 0.6, x + bend, base - hh)
        c.drawPath(p, stroke(col, rng.uniform(4, 8)))
        if rng.random() < 0.35:
            c.drawPath(oval(x + bend, base - hh - 26, 9, 30), fill(shade(col, -0.2)))
        x += rng.uniform(10, 30)


def _sampan(c, l, r, wl, tod, col=None, canopy=False, lantern=False, interior=False) -> float:
    """Xuồng gỗ nhìn ngang: mũi cong lên bên phải, đuôi bên trái. wl = mực nước. Trả về y mép mạn (gunwale).
    interior=True: nhìn hơi từ trên xuống — thấy mạn phía xa + lòng thuyền (người đứng / ngồi bên trong)."""
    col = col or WOOD[tod]
    L = r - l
    depth = L * 0.085
    top = wl - depth * 0.75
    if interior:
        rim = top - depth * 0.55                                   # mạn phía xa
        inner = poly([(l + L * 0.1, top), (l + L * 0.16, rim), (r - L * 0.2, rim), (r - L * 0.1, top - depth * 0.3),
                      (r - L * 0.14, top)])
        c.drawPath(inner, lin_paint((0, rim), (0, top), [shade(col, -0.45), shade(col, -0.25)]))
        c.drawLine(l + L * 0.16, rim, r - L * 0.2, rim, stroke(shade(col, 0.15), max(4.0, depth * 0.08)))
        for k in range(1, 6):                                          # đà ngang
            x = l + L * (0.18 + k * 0.11)
            c.drawLine(x, rim + 6, x - depth * 0.1, top, stroke(shade(col, -0.1), max(4.0, depth * 0.07), 0.8))
    p = skia.Path()
    p.moveTo(l, top - depth * 0.35)                        # đuôi
    p.quadTo(l + L * 0.06, top + depth * 0.05, l + L * 0.16, top)
    p.lineTo(r - L * 0.2, top)
    p.quadTo(r - L * 0.05, top - depth * 0.05, r, top - depth * 0.75)   # mũi vút
    p.quadTo(r - L * 0.06, wl + depth * 0.1, r - L * 0.24, wl + depth * 0.22)
    p.lineTo(l + L * 0.18, wl + depth * 0.22)
    p.quadTo(l + L * 0.03, wl + depth * 0.05, l, top - depth * 0.35)
    p.close()
    # bóng phản chiếu
    c.drawPath(oval((l + r) / 2, wl + depth * 0.4, L * 0.5, depth * 0.35), fill("#000000", 0.25))
    c.drawPath(p, lin_paint((0, top), (0, wl + depth * 0.22), [shade(col, 0.12), col, shade(col, -0.35)]))
    c.save()
    c.clipPath(p, doAntiAlias=True)
    for f in (0.35, 0.62):
        y = top + (wl + depth * 0.22 - top) * f
        c.drawLine(l, y, r, y, stroke(shade(col, -0.2), max(3.0, depth * 0.05), 0.7))
    c.drawRect(_R(l, wl - depth * 0.05, r, wl + depth * 0.4), fill(WATER[tod][0], 0.55))   # phần chìm dưới nước
    c.restore()
    c.drawLine(l + L * 0.16, top + depth * 0.06, r - L * 0.2, top + depth * 0.06,
               stroke(shade(col, 0.32), max(4.0, depth * 0.12)))                          # mép mạn
    c.drawCircle(r - L * 0.08, top - depth * 0.2, depth * 0.1, fill("#f0ece0"))           # mắt thuyền
    c.drawCircle(r - L * 0.08, top - depth * 0.2, depth * 0.05, fill("#c8352e"))
    if canopy:                                                                             # mui tre
        ml, mr = l + L * 0.08, l + L * 0.36
        mh = L * 0.2
        roof = skia.Path()                       # mui nhìn ngang: khối vòm đặc, nan tre dọc
        roof.moveTo(ml, top + depth * 0.05)
        roof.lineTo(ml, top - mh * 0.55)
        roof.cubicTo(ml, top - mh * 1.08, mr, top - mh * 1.08, mr, top - mh * 0.55)
        roof.lineTo(mr, top + depth * 0.05)
        roof.close()
        mc = {"day": "#b59a62", "dusk": "#7a6050", "night": "#46404e", "fog": "#a8987a"}[tod]
        c.drawPath(roof, lin_paint((ml, 0), (mr, 0), [shade(mc, -0.12), mc, shade(mc, 0.1), shade(mc, -0.15)]))
        c.save()
        c.clipPath(roof, doAntiAlias=True)
        for k in range(1, 12):
            x = ml + (mr - ml) * k / 12
            c.drawLine(x, top - mh * 1.1, x, top, stroke(shade(mc, -0.2), 5, 0.6))
        for f in (0.3, 0.62):
            c.drawLine(ml, top - mh * f, mr, top - mh * f, stroke(shade(mc, 0.18), 7, 0.5))
        c.restore()
        c.drawPath(roof, stroke(shade(mc, -0.3), 6, 0.8))
    if lantern:
        lx = r - L * 0.14
        c.drawLine(lx, top, lx, top - L * 0.26, stroke(shade(col, -0.2), max(5.0, depth * 0.08)))
        c.drawLine(lx, top - L * 0.26, lx + L * 0.05, top - L * 0.26, stroke(shade(col, -0.2), max(4.0, depth * 0.06)))
        _hang_lamp(c, lx + L * 0.05, top - L * 0.26, depth * 0.9, LIT[tod] or tod == "fog")
    return top


def _hang_lamp(c, x, y, s, lit=True) -> None:
    """Đèn bão treo (đèn dầu có quai)."""
    c.drawLine(x, y, x, y + s * 0.3, stroke("#2a2a2e", max(2.0, s * 0.04)))
    c.drawArc(_R(x - s * 0.22, y + s * 0.2, x + s * 0.22, y + s * 0.6), 180, 180, False, stroke("#3a3a40", max(2.0, s * 0.05)))
    c.drawPath(rrect(x - s * 0.2, y + s * 0.38, x + s * 0.2, y + s * 0.46, s * 0.03), fill("#3a3a40"))
    c.drawPath(oval(x, y + s * 0.66, s * 0.18, s * 0.22), fill("#f6e6b0" if lit else "#c8c4b8", 0.9))
    c.drawPath(rrect(x - s * 0.22, y + s * 0.86, x + s * 0.22, y + s * 0.98, s * 0.03), fill("#3a3a40"))
    if lit:
        c.drawPath(oval(x, y + s * 0.7, s * 0.05, s * 0.09), fill("#ff9a3a"))
        glow(c, x, y + s * 0.68, s * 5.5, "#ffc070", 0.5)


def _banyan(c, x, gy, s, col, seed=9) -> None:
    """Cây đa cổ: thân to xoắn, rễ phụ thả, tán rộng."""
    rng = random.Random(seed)
    trunk = poly([(x - 120 * s, gy), (x - 70 * s, gy - 300 * s), (x - 90 * s, gy - 620 * s), (x + 60 * s, gy - 640 * s),
                  (x + 80 * s, gy - 320 * s), (x + 150 * s, gy)])
    c.drawPath(trunk, fill(shade(col, 0.1)))
    for k in range(5):
        bx = x - 80 * s + k * 40 * s
        c.drawLine(bx, gy - 600 * s, bx + rng.uniform(-60, 60) * s, gy - 60 * s, stroke(shade(col, 0.18), 6 * s, 0.7))
    for a, L in ((-150, 420), (-115, 380), (-60, 400), (-25, 460)):
        rd = math.radians(a)
        c.drawLine(x, gy - 600 * s, x + math.cos(rd) * L * s, gy - 600 * s + math.sin(rd) * L * s * 0.6,
                   stroke(shade(col, 0.1), 34 * s))
    for _ in range(26):
        cx = x + rng.uniform(-640, 640) * s
        cy = gy - rng.uniform(700, 1060) * s
        c.drawCircle(cx, cy, rng.uniform(120, 220) * s, fill(col))
    for _ in range(9):                                                                    # rễ phụ (vài chùm ngắn)
        rx = x + rng.uniform(-420, 420) * s
        top = gy - rng.uniform(660, 720) * s
        for d in (-6, 0, 7):
            c.drawLine(rx + d * s, top, rx + d * 1.4 * s, top + rng.uniform(120, 260) * s,
                       stroke(shade(col, 0.12), rng.uniform(4, 7) * s, 0.8))


def _incense(c, x, y, s, lit) -> None:
    """Bát hương + 3 nén nhang."""
    c.drawPath(rrect(x - 34 * s, y - 40 * s, x + 34 * s, y, 10 * s), fill("#8a6a3a"))
    c.drawPath(rrect(x - 38 * s, y - 46 * s, x + 38 * s, y - 36 * s, 4 * s), fill("#a8844a"))
    for dx in (-12, 0, 12):
        c.drawLine(x + dx * s, y - 44 * s, x + dx * 1.6 * s, y - 120 * s, stroke("#c86a4a", 3.5 * s))
        if lit:
            c.drawCircle(x + dx * 1.6 * s, y - 121 * s, 4 * s, fill("#ff5a2a"))
            glow(c, x + dx * 1.6 * s, y - 121 * s, 26 * s, "#ff6a3a", 0.6)
    if lit:
        smoke = skia.Path()
        smoke.moveTo(x, y - 125 * s)
        smoke.cubicTo(x + 30 * s, y - 180 * s, x - 30 * s, y - 230 * s, x + 10 * s, y - 300 * s)
        c.drawPath(smoke, stroke("#d8d8d8", 4 * s, 0.35))


def _grave(c, x, base, s, tod, seed=1, kind="tiled", lit=False) -> None:
    """Mộ xây kiểu làng quê: nền thấp, thân mộ khum, bia có mái cong; 'earth' = mộ đất phủ cỏ."""
    rng = random.Random(seed)
    stone = {"day": "#b9b2a2", "dusk": "#8a7e86", "night": "#5a6478", "fog": "#b2aea2"}[tod]
    stone = shade(stone, rng.uniform(-0.08, 0.06))
    dark = shade(stone, -0.28)
    w = 300 * s
    c.drawPath(oval(x, base + 6 * s, w * 0.62, 18 * s), fill("#000000", 0.25))
    if kind == "earth":
        mound = skia.Path()
        mound.moveTo(x - w * 0.55, base)
        mound.cubicTo(x - w * 0.45, base - 150 * s, x + w * 0.45, base - 150 * s, x + w * 0.55, base)
        mound.close()
        c.drawPath(mound, fill(shade(GROUND[tod], -0.05)))
        _grass(c, x - w * 0.45, x + w * 0.45, base - 90 * s, base, int(18 * s) + 6, seed, GRASS[tod])
        c.drawPath(rrect(x - 26 * s, base - 170 * s, x + 26 * s, base - 40 * s, 8 * s), fill(shade(stone, -0.1)))
        return
    c.drawRect(_R(x - w * 0.5, base - 40 * s, x + w * 0.5, base), fill(dark))                  # nền
    c.drawRect(_R(x - w * 0.5, base - 46 * s, x + w * 0.5, base - 36 * s), fill(stone))
    body = skia.Path()                                                                         # thân mộ khum
    body.moveTo(x - w * 0.42, base - 40 * s)
    body.cubicTo(x - w * 0.4, base - 150 * s, x + w * 0.4, base - 150 * s, x + w * 0.42, base - 40 * s)
    body.close()
    c.drawPath(body, lin_paint((0, base - 150 * s), (0, base - 40 * s), [shade(stone, 0.12), shade(stone, -0.12)]))
    bx = x - w * 0.36                                                                          # bia đầu mộ
    c.drawPath(rrect(bx - 60 * s, base - 250 * s, bx + 60 * s, base - 40 * s, 6 * s), fill(stone))
    c.drawPath(rrect(bx - 44 * s, base - 220 * s, bx + 44 * s, base - 70 * s, 4 * s), fill(dark))
    for k in range(4):                                                                         # vạch chữ (không đọc được)
        c.drawLine(bx - 26 * s, base - (196 - k * 30) * s, bx + 26 * s, base - (196 - k * 30) * s,
                   stroke(shade(stone, 0.25), 5 * s, 0.6))
    roof = poly([(bx - 84 * s, base - 248 * s), (bx + 84 * s, base - 248 * s), (bx + 64 * s, base - 274 * s),
                 (bx + 74 * s, base - 292 * s), (bx, base - 282 * s), (bx - 74 * s, base - 292 * s),
                 (bx - 64 * s, base - 274 * s)])
    c.drawPath(roof, fill(shade(stone, -0.18)))
    if rng.random() < 0.5:                                                                     # rêu / vết ố
        c.drawPath(oval(x + w * 0.1, base - 70 * s, 50 * s, 20 * s), fill("#4a5a3a", 0.35))
    _incense(c, bx + 100 * s, base - 4 * s, s * 0.8, lit)


def _night_veil(c, tod, a=0.18) -> None:
    if tod == "night":
        c.drawRect(_R(0, 0, W, H), fill("#0a1224", a))


def _fog_veil(c, tod, y=1200) -> None:
    if tod == "fog":
        c.drawRect(_R(0, 0, W, H), lin_paint((0, 0), (0, H), [("#e4e1d6", 0.08), ("#e4e1d6", 0.3), ("#e4e1d6", 0.12)],
                                              [0, 0.55, 1]))
        _mist(c, y, 240, 0.42, seed=11, n=11)
        _mist(c, y + 560, 180, 0.26, seed=12, n=8)
    elif tod == "night":
        _mist(c, y + 120, 160, 0.14, "#9fb0d0", seed=13, n=8)


def _slot(x, y, scale, **kw) -> dict:
    return {"x": round(x), "y": round(y), "scale": round(scale, 3), **kw}


# =================================================================== 1. countryside river
def scene_song_nuoc_que(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 1080
    _sky(c, tod, HZ)
    _treeline(c, HZ, FAR2[tod], seed=3, top=HZ - 210)
    for x, h, lean in ((260, 520, 0.1), (520, 460, -0.06), (1700, 560, 0.12), (2380, 430, -0.1), (3420, 600, 0.06),
                       (3650, 480, -0.08)):
        _coconut(c, x, HZ + 4, h, FAR[tod], lean)
    _bamboo(c, 900, HZ + 4, 520, FAR[tod], n=8, seed=4)
    _bamboo(c, 2900, HZ + 4, 460, FAR[tod], n=6, seed=6)
    _stilt_hut(c, 1180, HZ + 10, 230, shade(FAR[tod], 0.08), LIT[tod])
    _stilt_hut(c, 3080, HZ + 10, 190, shade(FAR[tod], 0.05), LIT[tod] and tod == "night")
    _water(c, HZ, 1790, tod, seed=5, refl_x=2950 if tod == "night" else 1150)
    _sampan(c, 2050, 2550, 1240, tod, col=shade(WOOD[tod], -0.15))                       # xuồng xa
    for x, y, sc in ((500, 1500, 0.9), (1500, 1380, 0.6), (2700, 1620, 1.1), (3350, 1440, 0.7), (900, 1700, 1.2)):
        _hyacinth(c, x, y, sc, tod)
    # bờ đất tiền cảnh
    bank = skia.Path()
    bank.moveTo(0, 1760)
    bank.cubicTo(900, 1720, 2600, 1800, W, 1740)
    bank.lineTo(W, H)
    bank.lineTo(0, H)
    bank.close()
    c.drawPath(bank, lin_paint((0, 1740), (0, H), [GROUND[tod], shade(GROUND[tod], -0.3)]))
    c.drawPath(bank, stroke(shade(WATER[tod][0], 0.2), 6, 0.5))
    _grass(c, 0, W, 1790, 2150, 120, 7, GRASS[tod])
    _reeds(c, 0, 320, 1900, 360, GRASS[tod], seed=8)
    _reeds(c, 3560, W, 1880, 330, GRASS[tod], seed=9)
    _fog_veil(c, tod, 1150)
    _night_veil(c, tod)
    _vignette(c, 0.36)
    slots = {"far_left": _slot(600, 1985, 1.0), "left": _slot(1150, 1990, 1.0), "center": _slot(1920, 1995, 1.0),
             "right": _slot(2700, 1990, 1.0), "far_right": _slot(3250, 1985, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1995)


# =================================================================== 2. village cemetery
def scene_nghia_dia_lang(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 1240
    _sky(c, tod, HZ)
    _treeline(c, HZ, FAR2[tod], seed=21, top=HZ - 180)
    _bamboo(c, 420, HZ + 10, 700, FAR[tod], n=10, seed=22)
    _bamboo(c, 3400, HZ + 10, 640, FAR[tod], n=9, seed=23)
    _banyan(c, 3350, HZ + 30, 0.62, FAR[tod], seed=24)
    c.drawRect(_R(0, HZ, W, H), lin_paint((0, HZ), (0, H), [shade(GROUND[tod], 0.06), shade(GROUND[tod], -0.32)]))
    path = poly([(1760, HZ + 20), (2080, HZ + 20), (2600, H), (1240, H)])                  # lối mòn giữa
    c.drawPath(path, fill(shade(GROUND[tod], 0.12), 0.7))
    _grass(c, 0, W, HZ + 40, H - 10, 260, 25, GRASS[tod])
    lit = tod in ("night", "dusk")
    rng = random.Random(26)
    # hàng xa -> gần (để trống giữa cho nhân vật)
    for x in (260, 680, 1100, 1480, 2380, 2780, 3180, 3600):
        _grave(c, x + rng.uniform(-40, 40), HZ + 130, 0.55, tod, seed=int(x), kind="earth" if rng.random() < 0.3 else "tiled",
               lit=lit and rng.random() < 0.4)
    for x in (200, 780, 1320, 2600, 3150, 3700):
        _grave(c, x + rng.uniform(-50, 50), HZ + 400, 0.85, tod, seed=int(x) + 5, kind="earth" if rng.random() < 0.25 else "tiled",
               lit=lit and rng.random() < 0.5)
    _grave(c, 330, 2080, 1.25, tod, seed=91, lit=lit)
    _grave(c, 3530, 2070, 1.2, tod, seed=92, kind="earth")
    _fog_veil(c, tod, HZ + 120)
    _night_veil(c, tod, 0.22)
    _vignette(c, 0.45)
    slots = {"left": _slot(1150, 1960, 1.0), "center": _slot(1920, 1975, 1.0), "right": _slot(2700, 1960, 1.0),
             "far_left": _slot(820, 1900, 0.95), "far_right": _slot(3000, 1900, 0.95),
             "far_center": _slot(1920, 1560, 0.62)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1975)


# =================================================================== 3. village river landing
def scene_ben_song_lang(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 1060
    _sky(c, tod, HZ)
    _treeline(c, HZ, FAR2[tod], seed=41, top=HZ - 150)
    for x, h, lean in ((2300, 460, 0.08), (2900, 520, -0.1), (3500, 440, 0.06)):
        _coconut(c, x, HZ + 4, h, FAR[tod], lean)
    _stilt_hut(c, 2600, HZ + 10, 200, shade(FAR[tod], 0.06), LIT[tod])
    _water(c, HZ, H, tod, seed=42, refl_x=2950 if tod == "night" else 1150)
    for x, y, sc in ((2500, 1300, 0.7), (3500, 1500, 0.9)):
        _hyacinth(c, x, y, sc, tod)
    # bờ đất bên trái + bậc đá xuống nước
    bank = poly([(0, 1680), (1500, 1690), (1650, 1700), (2050, 1820), (2050, H), (0, H)])
    c.drawPath(bank, lin_paint((0, 1680), (0, H), [GROUND[tod], shade(GROUND[tod], -0.32)]))
    stone = {"day": "#a8a294", "dusk": "#6e6670", "night": "#323a4c", "fog": "#a6a298"}[tod]
    for k in range(6):                                                                     # bậc đá
        x0 = 1500 + k * 90
        y0 = 1700 + k * 40
        c.drawRect(_R(x0, y0, x0 + 170, y0 + 44), fill(shade(stone, -0.04 * k)))
        c.drawRect(_R(x0, y0, x0 + 170, y0 + 8), fill(shade(stone, 0.18)))
    _banyan(c, 480, 1700, 0.78, FAR[tod] if tod != "day" else "#3e5a36", seed=43)
    _grass(c, 0, 1500, 1700, 2140, 70, 44, GRASS[tod])
    # cầu tàu gỗ
    wood = WOOD[tod]
    deck = 1770
    for x in range(2130, 3760, 230):                                                       # cọc
        c.drawRect(_R(x - 16, deck, x + 16, 2080), fill(shade(wood, -0.25)))
        c.drawPath(oval(x, 2080, 40, 10), fill(shade(WATER[tod][0], 0.25), 0.5))
    c.drawRect(_R(1980, deck - 34, 3780, deck), fill(wood))
    for x in range(1990, 3780, 58):
        c.drawLine(x, deck - 34, x, deck, stroke(shade(wood, -0.18), 3, 0.7))
    c.drawRect(_R(1980, deck - 34, 3780, deck - 26), fill(shade(wood, 0.25)))
    for x in (2140, 3740):                                                                 # cột buộc + đèn
        c.drawRect(_R(x - 14, deck - 200, x + 14, deck - 30), fill(shade(wood, -0.2)))
    c.drawRect(_R(3726, deck - 620, 3748, deck - 30), fill(shade(wood, -0.3)))
    c.drawLine(3737, deck - 600, 3660, deck - 600, stroke(shade(wood, -0.3), 10))
    _hang_lamp(c, 3660, deck - 600, 120, LIT[tod])
    # xuồng buộc cạnh cầu
    _sampan(c, 2200, 3500, 2010, tod)
    c.drawLine(2140, deck - 160, 2300, 2010 - 90, stroke("#c8b48a" if tod != "night" else "#5a5a64", 4))
    _sampan(c, 2700, 3820, 2140, tod, col=shade(WOOD[tod], 0.1))
    _fog_veil(c, tod, 1180)
    _night_veil(c, tod)
    _vignette(c, 0.38)
    slots = {"left": _slot(820, 1880, 0.95), "center": _slot(1300, 1890, 0.95), "steps": _slot(1720, 1880, 0.95),
             "pier": _slot(2650, deck - 20, 0.95), "right": _slot(3250, deck - 20, 0.95),
             "far_left": _slot(380, 1870, 0.95)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1890)


# =================================================================== 4. sampan floating mid-river
def scene_thuyen_tren_song(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 1150
    _sky(c, tod, HZ)
    _treeline(c, HZ, FAR2[tod], seed=61, top=HZ - 130)
    for x, h, lean in ((400, 380, 0.08), (1300, 420, -0.06), (3300, 400, 0.1)):
        _coconut(c, x, HZ + 4, h, FAR[tod], lean)
    _bamboo(c, 2300, HZ + 4, 380, FAR[tod], n=6, seed=62)
    _water(c, HZ, H, tod, seed=63, refl_x=2950 if tod == "night" else 1150)
    for x, y, sc in ((300, 1500, 0.9), (3500, 1420, 0.7), (3300, 2050, 1.3), (500, 2080, 1.2)):
        _hyacinth(c, x, y, sc, tod)
    wl = 1880
    gun = _sampan(c, 780, 3180, wl, tod, canopy=True, lantern=True, interior=True)
    # mái chèo gác ngang mạn
    c.drawLine(1500, gun - 30, 2700, gun + 140, stroke(shade(WOOD[tod], 0.15), 14))
    c.drawPath(oval(2760, gun + 170, 90, 30), fill(shade(WOOD[tod], 0.15)))
    # gợn nước quanh thân thuyền
    for k in range(5):
        c.drawPath(oval(1980, wl + 40 + k * 26, 1250 + k * 90, 14 + k * 3),
                   stroke(shade(WATER[tod][0], 0.35), 4, 0.35 - k * 0.05))
    _fog_veil(c, tod, 1250)
    _night_veil(c, tod, 0.16)
    _vignette(c, 0.4)
    clip = round(gun + 8)
    feet = round(gun + 190)       # chân trong lòng thuyền: mạn gần che tới khoảng đầu gối
    slots = {"left": _slot(1650, feet, 1.0, clip_bottom=clip), "center": _slot(2150, feet, 1.0, clip_bottom=clip),
             "right": _slot(2650, feet, 1.0, clip_bottom=clip),
             "boat_sit": _slot(1650, feet, 1.0, clip_bottom=clip, pose="sit"),
             "boat_sit_right": _slot(2600, feet, 1.0, clip_bottom=clip, pose="sit"),
             "far_left": _slot(1650, feet, 1.0, clip_bottom=clip), "far_right": _slot(2650, feet, 1.0, clip_bottom=clip)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=feet)


# =================================================================== registration
LIBRARY_SCENES = {
    "song_nuoc_que": scene_song_nuoc_que,
    "nghia_dia_lang": scene_nghia_dia_lang,
    "ben_song_lang": scene_ben_song_lang,
    "thuyen_tren_song": scene_thuyen_tren_song,
}

LIBRARY_TAGS = {
    "song_nuoc_que": ["sông nước", "miền tây", "đồng quê", "dòng sông", "cây dừa", "bụi tre", "lục bình", "nhà sàn",
                      "bờ sông", "river", "countryside river", "mekong", "coconut palms", "bamboo", "water hyacinth",
                      "riverbank", "rural"],
    "nghia_dia_lang": ["nghĩa địa", "nghĩa trang", "mộ", "bia mộ", "bát hương", "nhang", "lũy tre", "cây đa",
                       "ma", "cemetery", "graveyard", "village cemetery", "tombs", "headstones", "incense",
                       "banyan", "bamboo", "haunted"],
    "ben_song_lang": ["bến sông", "bến đò", "cầu tàu gỗ", "bậc đá", "cây đa", "xuồng", "đèn bão", "river landing",
                      "ferry landing", "wooden jetty", "stone steps", "banyan tree", "sampan", "lantern"],
    "thuyen_tren_song": ["thuyền", "xuồng", "ghe", "trên sông", "mui thuyền", "mái chèo", "đèn bão", "giữa sông",
                         "boat", "sampan", "on the river", "boat canopy", "oar", "lantern", "mid-river"],
}

TOD_VI: dict[str, str] = {}
TOD_EN: dict[str, str] = {}
TOD_SCHEMA: dict[str, str] = {}
TOD_FLOW: dict[str, str] = {}
