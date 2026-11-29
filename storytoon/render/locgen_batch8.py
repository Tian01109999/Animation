"""Batch-8 library locations (provenance 'procedural_library'): the house-sitter story (old two-storey house by a
lotus pond, its rooms, the village road, a cafe counter, a dialysis room).

Flat side-view vector drawings in skia (original, no tracing). Baked text is ENGLISH and generic: house number 99/7,
NOV calendar, FRESH FRUIT cart, LOTUS VILLAGE sign, JASMINE RICE sack, door numbers 1-3, BEAN HOUSE / MENU / TIP.
Seat slots carry pose="sit" so no auto chair is added there (render/seats.py).

Registered into locgen.LIBRARY_SCENES / LIBRARY_TAGS at the end of locgen (like batches 5 and 7).
"""
from __future__ import annotations

import math
import random

import skia

from .locgen import H, W, Scene, _Bake, _R, _vignette, glow, lin_paint, new_surface, rad_paint, vgrad
from .skutil import fill, oval, poly, rrect, shade, stroke


def _slot(x, y, scale, **kw) -> dict:
    return {"x": round(x), "y": round(y), "scale": round(scale, 3), **kw}


def _plaster(c, l, t, r, b, base, seed=1, n=60) -> None:
    c.drawRect(_R(l, t, r, b), fill(base))
    rng = random.Random(seed)
    for _ in range(n):
        x, y = rng.uniform(l, r), rng.uniform(t, b)
        rx = rng.uniform(80, 320)
        p = fill(shade(base, rng.uniform(-0.06, 0.05)), 0.5)
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 40))
        c.drawOval(_R(x - rx, y - rx * 0.4, x + rx, y + rx * 0.4), p)


def _night(c, a=0.55, col="#0e1424") -> None:
    c.drawRect(_R(0, 0, W, H), fill(col, a))


def _panel_door(c, l, t, r, b, col="#7a4a2a", knob=True, peep=False) -> None:
    c.drawRect(_R(l - 30, t - 30, r + 30, b), fill(shade(col, -0.3)))
    c.drawRect(_R(l, t, r, b), lin_paint((l, 0), (r, 0), [shade(col, 0.08), col, shade(col, -0.08)]))
    ph = (b - t - 160) / 3
    for k in range(3):
        y = t + 50 + k * (ph + 30)
        c.drawRect(_R(l + 50, y, r - 50, y + ph), stroke(shade(col, -0.3), 12))
    if knob:
        c.drawCircle(r - 70, (t + b) / 2 + 60, 22, fill("#d8b060"))
        c.drawRect(_R(r - 84, (t + b) / 2 + 100, r - 56, (t + b) / 2 + 150), fill("#c8a050"))
    if peep:
        c.drawCircle((l + r) / 2, t + 200, 12, fill("#d8b060"))


def _bookshelf(c, l, t, r, b, seed=3, photo=True) -> None:
    c.drawRect(_R(l, t, r, b), fill("#7a4a2a"))
    c.drawRect(_R(l + 22, t + 22, r - 22, b - 22), fill("#3e2414"))
    rng = random.Random(seed)
    rows = 5
    sh = (b - t - 44) / rows
    cols = ["#e8e0d0", "#3a5a8a", "#a8342a", "#d8c8a0", "#5a7a4a", "#7a4a8a", "#c8b8a0"]
    for i in range(rows):
        y1 = t + 22 + (i + 1) * sh
        c.drawRect(_R(l, y1 - 14, r, y1), fill("#7a4a2a"))
        x = l + 40
        while x < r - 70:
            bw = rng.uniform(28, 48)
            bh = sh * rng.uniform(0.6, 0.88)
            if photo and i == rows - 2 and x > l + (r - l) * 0.45 and x < l + (r - l) * 0.55:
                c.drawRect(_R(x, y1 - 14 - sh * 0.62, x + sh * 0.55, y1 - 14), fill("#d8b860"))
                c.drawRect(_R(x + 12, y1 - 2 - sh * 0.62, x + sh * 0.55 - 12, y1 - 26), fill("#e8e0c8"))
                c.drawCircle(x + sh * 0.2, y1 - sh * 0.42, sh * 0.06, fill("#b0a0c0"))
                c.drawRect(_R(x + sh * 0.12, y1 - sh * 0.36, x + sh * 0.28, y1 - 30), fill("#9a88b0"))
                c.drawRect(_R(x + sh * 0.32, y1 - sh * 0.28, x + sh * 0.44, y1 - 30), fill("#e8c040"))
                x += sh * 0.55 + 10
                continue
            c.drawRect(_R(x, y1 - 14 - bh, x + bw, y1 - 14), fill(rng.choice(cols)))
            x += bw + rng.uniform(2, 8)


def _wall_clock(c, cx, cy, R, rim="#7a4a2a") -> None:
    c.drawCircle(cx, cy, R, fill(rim))
    c.drawCircle(cx, cy, R * 0.86, fill("#f4f0e6"))
    for k in range(12):
        a = math.radians(k * 30)
        c.drawLine(cx + math.cos(a) * R * 0.72, cy + math.sin(a) * R * 0.72, cx + math.cos(a) * R * 0.8,
                   cy + math.sin(a) * R * 0.8, stroke("#3a3a3a", 5))
    c.drawLine(cx, cy, cx, cy - R * 0.62, stroke("#2a2a2a", 9))
    c.drawLine(cx, cy, cx + 2, cy - R * 0.45, stroke("#2a2a2a", 12))
    c.drawCircle(cx, cy, 10, fill("#2a2a2a"))


def _old_tv(c, l, t, w, h) -> None:
    c.drawLine(l + w * 0.4, t, l + w * 0.18, t - h * 0.45, stroke("#3a3a3a", 6))
    c.drawLine(l + w * 0.6, t, l + w * 0.82, t - h * 0.45, stroke("#3a3a3a", 6))
    c.drawPath(rrect(l, t, l + w, t + h, 26), fill("#4a4a52"))
    c.drawPath(rrect(l + 30, t + 30, l + w - 60, t + h - 30, 18), fill("#16171c"))
    c.drawCircle(l + w - 32, t + 60, 8, fill("#9a9aa0"))


def _lamp(c, x, base_y, h, lit=True) -> None:
    c.drawRect(_R(x - 10, base_y - h, x + 10, base_y), fill("#e8dcc0"))
    c.drawPath(poly([(x - 110, base_y - h + 130), (x + 110, base_y - h + 130), (x + 70, base_y - h), (x - 70, base_y - h)]),
               fill("#f2e2b0"))
    if lit:
        glow(c, x, base_y - h + 80, 700, "#ffd890", 0.45)


def _sofa_wood(c, l, r, floor, cush="#3e5a4a") -> None:
    wood = "#8a5a30"
    seat_y = floor - 300
    c.drawRect(_R(l, floor - 640, r, floor - 600), fill(wood))
    for k in range(int((r - l) / 60) + 1):
        c.drawLine(l + k * 60, floor - 600, l + k * 60, floor - 420, stroke(wood, 8))
    c.drawLine(l, floor - 420, r, floor - 420, stroke(wood, 14))
    n = 3
    cw = (r - l - 120) / n
    for k in range(n):
        x = l + 60 + k * cw
        c.drawPath(rrect(x + 10, floor - 560, x + cw - 10, seat_y, 40), fill(cush))
    c.drawPath(rrect(l + 40, seat_y - 20, r - 40, seat_y + 90, 30), fill(shade(cush, -0.1)))
    c.drawPath(rrect(l - 40, floor - 420, l + 60, floor - 20, 30), fill(wood))
    c.drawPath(rrect(r - 60, floor - 420, r + 40, floor - 20, 30), fill(wood))
    c.drawRect(_R(l + 40, seat_y + 90, r - 40, seat_y + 140), fill(wood))
    for x in (l + 60, r - 60):
        c.drawRect(_R(x - 14, seat_y + 140, x + 14, floor), fill(shade(wood, -0.2)))


def _window_blinds(c, l, t, r, b, night=False, curtain=True) -> None:
    c.drawRect(_R(l - 20, t - 20, r + 20, b + 20), fill("#6a3e22"))
    c.drawRect(_R(l, t, r, b), lin_paint((0, t), (0, b), ["#1a2a4a", "#22345a"] if night else ["#a8c8e0", "#c8dcea"]))
    for k in range(1, 12):
        y = t + k * (b - t) / 12
        c.drawLine(l, y, r, y, stroke("#d8dce4" if not night else "#8a94aa", 5, 0.8))
    if curtain:
        c.drawPath(poly([(l - 80, t - 40), (l + (r - l) * 0.45, t - 40), (l + (r - l) * 0.3, b + 60), (l - 80, b + 60)]),
                   fill("#5a3424"))


# =================================================================== 1. living room (side view)
def scene_phong_khach_sofa_ke_sach(tod: str) -> Scene:
    night = tod in ("night", "dark")
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1980, "#c8ad8a", seed=2)
    c.drawRect(_R(0, 1960, W, H), lin_paint((0, 1960), (0, H), ["#5a3e2a", "#3a2618"]))
    c.drawPath(oval(1900, 2080, 1100, 70), stroke("#6a4430", 10, 0.6))
    _panel_door(c, 70, 610, 600, 1960, peep=True)
    _window_blinds(c, 820, 620, 1580, 1380, night=night)
    _sofa_wood(c, 1780, 2980, 1960)
    c.drawPath(poly([(1900, 1600), (2300, 1580), (2380, 1820), (1960, 1840)]), fill("#7a2a2a"))
    c.drawRect(_R(3000, 1600, 3340, 1630), fill("#7a4a2a"))
    for x in (3030, 3310):
        c.drawRect(_R(x - 10, 1630, x + 10, 1960), fill("#6a3e22"))
    c.drawPath(rrect(3060, 1540, 3150, 1600, 8), fill("#2a2a2e"))
    c.drawPath(poly([(3100, 1600), (3120, 1800), (3080, 1960)]), stroke("#1a1a1a", 4))
    _lamp(c, 3200, 1600, 620, lit=True)
    _bookshelf(c, 3420, 820, 3990, 1960)
    _wall_clock(c, 3600, 560, 120)
    c.drawRect(_R(3330, 360, 3860, 384), fill("#7a4a2a"))
    for x, col in ((3420, "#d86a8a"), (3600, "#d8b040"), (3780, "#e8c040")):
        c.drawCircle(x, 340, 24, fill(col))
    if night:
        _night(c, 0.55 if tod == "night" else 0.72)
        glow(c, 3200, 1100, 1100, "#ffd890", 0.4 if tod == "night" else 0.25)
    _vignette(c, 0.45)
    slots = {"sofa": _slot(2380, 1960, 1.0, pose="sit"), "left": _slot(1100, 1960, 1.0), "center": _slot(1700, 1960, 1.0),
             "right": _slot(3200, 1960, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1960)


# =================================================================== 2. kitchen with fridge
def scene_bep_nha_tu_lanh(tod: str) -> Scene:
    night = tod == "night"
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1900, "#d2d0c8", seed=4)
    c.drawRect(_R(0, 1880, W, H), fill("#6a6a6e"))
    for x in range(0, W, 300):
        c.drawLine(x, 1880, x - 120, H, stroke("#5a5a5e", 4))
    c.drawRect(_R(0, 0, 3000, 80), fill("#8a5a30"))
    for k in range(5):
        x = 60 + k * 590
        c.drawPath(rrect(x, 100, x + 560, 480, 10), fill("#9a6434"))
        c.drawPath(rrect(x + 30, 130, x + 530, 450, 8), stroke("#7a4a22", 8))
    c.drawRect(_R(80, 600, 2900, 1230), fill("#eef0f2"))
    for x in range(80, 2900, 120):
        c.drawLine(x, 600, x, 1230, stroke("#c8ccd2", 3))
    for y in range(600, 1230, 120):
        c.drawLine(80, y, 2900, y, stroke("#c8ccd2", 3))
    c.drawRect(_R(1100, 40, 1980, 520), fill("#6a3e22"))
    c.drawRect(_R(1130, 70, 1950, 490), lin_paint((0, 70), (0, 490), ["#1a2440", "#22305a"] if night else ["#a8c8e0", "#c8dcea"]))
    if not night:
        c.drawRect(_R(1130, 330, 1950, 490), fill("#4a7a5a"))
    c.drawLine(1540, 70, 1540, 490, stroke("#6a3e22", 14))
    for x, col, r_ in ((1820, "#2a2a2e", 120), (2080, "#8a6a4a", 100), (2300, "#c8352e", 82)):
        c.drawLine(x, 170, x, 330 - r_ + 200, stroke("#3a3a3a", 4))
        c.drawCircle(x, 330, r_, fill(col))
        c.drawLine(x, 330 + r_, x, 330 + r_ + 140, stroke(col, 18))
    c.drawPath(rrect(370, 860, 820, 1100, 6), stroke("#9a9aa0", 6))
    for k in range(6):
        c.drawPath(oval(440 + k * 64, 990, 26, 100), fill(["#f2f0ea", "#c8dcea"][k % 2]))
    c.drawRect(_R(80, 1100, 2900, 1170), fill("#a8a29a"))
    c.drawRect(_R(1300, 1090, 1750, 1150), fill("#d8dce2"))
    c.drawPath(poly([(1640, 1100), (1640, 800), (1740, 800)]), stroke("#b0b4ba", 18))
    c.drawPath(rrect(2300, 860, 2580, 1100, 30), fill("#eeeae4"))
    c.drawPath(rrect(2300, 860, 2580, 910, 20), fill("#d8786a"))
    for k in range(5):
        x = 80 + k * 564
        c.drawPath(rrect(x + 10, 1170, x + 554, 1860, 8), fill("#9a6434"))
        c.drawPath(rrect(x + 40, 1200, x + 524, 1830, 6), stroke("#7a4a22", 8))
        c.drawCircle(x + 450, 1400, 14, fill("#d8d0c0"))
    c.drawRect(_R(80, 1860, 2900, 1880), fill("#5a3a20"))
    c.drawRect(_R(3060, 380, 3340, 820), fill("#f2f0ea"))
    c.drawRect(_R(3060, 380, 3340, 500), fill("#c8352e"))
    bk.text(c, "NOV", 3200, 445, 70, "#ffffff")
    for r_ in range(4):
        for k in range(5):
            c.drawRect(_R(3085 + k * 50, 530 + r_ * 70, 3120 + k * 50, 570 + r_ * 70), fill("#a8a8a8"))
    c.drawPath(rrect(3380, 620, 3820, 1880, 30), fill("#c8ccd2"))
    c.drawLine(3380, 1040, 3820, 1040, stroke("#9aa0a8", 6))
    c.drawRect(_R(3780, 700, 3800, 980), fill("#9aa0a8"))
    c.drawRect(_R(3440, 660, 3580, 690), fill("#c8352e"))
    c.drawRect(_R(3480, 760, 3640, 960), fill("#f6f2e6"))
    c.drawCircle(3560, 760, 16, fill("#c8352e"))
    for k in range(5):
        c.drawLine(3500, 810 + k * 26, 3620, 810 + k * 26, stroke("#6a78a8", 3))
    for (x, y, col) in ((3720, 1180, "#3a6ac8"), (3460, 1500, "#d8b040"), (3650, 1700, "#c8407a")):
        c.drawCircle(x, y, 22, fill(col))
    c.drawRect(_R(3560, 1340, 3720, 1520), fill("#e8e4dc"))
    if night:
        _night(c, 0.62)
        glow(c, 3600, 1300, 900, "#c8d8ff", 0.15)
    _vignette(c, 0.45)
    slots = {"center": _slot(1700, 1880, 1.0), "left": _slot(800, 1880, 1.0), "fridge": _slot(3300, 1880, 1.0),
             "right": _slot(3300, 1880, 1.0), "kneel": _slot(2000, 1880, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1880)


# =================================================================== 3. front porch
def scene_hien_nha_long_chim(tod: str) -> Scene:
    night = tod == "night"
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    c.drawRect(_R(0, 0, 640, 1860), lin_paint((0, 0), (0, 1860), ["#1a2a4a", "#22345a"] if night else ["#8ab8d8", "#a8cce0"]))
    if not night:
        c.drawRect(_R(0, 1500, 640, 1860), fill("#5a8a4a"))
    c.drawLine(80, 1860, 240, 900, stroke("#5a4030", 36))
    for (x, y, r_) in ((120, 600, 220), (360, 520, 200), (260, 820, 180), (520, 760, 160)):
        c.drawCircle(x, y, r_, fill("#3a6a3a" if not night else "#1e3424"))
    _plaster(c, 640, 0, W, 1880, "#e2d8c4", seed=7)
    c.drawRect(_R(640, 0, 800, 1880), fill("#d8ccb4"))
    c.drawRect(_R(640, 0, W, 60), fill("#c8b898"))
    cx, cy = 1360.0, 700.0
    c.drawLine(cx, 60, cx, cy - 200, stroke("#3a3a3a", 4))
    p = skia.Path()
    p.moveTo(cx - 170, cy + 160)
    p.cubicTo(cx - 170, cy - 220, cx + 170, cy - 220, cx + 170, cy + 160)
    c.drawPath(p, stroke("#c8a060", 6))
    for k in range(-5, 6):
        q = skia.Path()
        q.moveTo(cx + k * 30, cy + 160)
        q.quadTo(cx + k * 22, cy - 120, cx, cy - 190)
        c.drawPath(q, stroke("#c8a060", 3))
    c.drawRect(_R(cx - 200, cy + 150, cx + 200, cy + 190), fill("#9a6a34"))
    c.drawLine(cx - 130, cy + 40, cx + 130, cy + 40, stroke("#7a4a22", 8))
    c.drawCircle(cx + 10, cy - 10, 56, fill("#1a1a24"))
    c.drawCircle(cx + 50, cy - 60, 36, fill("#1a1a24"))
    c.drawPath(poly([(cx + 80, cy - 66), (cx + 130, cy - 56), (cx + 82, cy - 48)]), fill("#f0a030"))
    c.drawCircle(cx + 58, cy - 66, 8, fill("#f2f0ea"))
    c.drawPath(poly([(cx - 40, cy + 10), (cx - 110, cy + 60), (cx - 50, cy + 30)]), fill("#1a1a24"))
    _panel_door(c, 2580, 640, 3180, 1880, col="#5a3018", peep=True)
    bk.text(c, "99/7", 3420, 1090, 70, "#3a2a1c")
    c.drawRect(_R(3310, 1030, 3530, 1140), stroke("#c8b898", 4))
    c.drawPath(poly([(3420, 420), (3500, 500), (3340, 500)]), fill("#2a2a2a"))
    c.drawPath(rrect(3360, 500, 3480, 760, 10), fill("#f6f0dc" if not night else "#ffe8a0"))
    c.drawPath(rrect(3360, 500, 3480, 760, 10), stroke("#2a2a2a", 8))
    if night:
        glow(c, 3420, 640, 900, "#ffd890", 0.5)
    c.drawRect(_R(1600, 1480, 2240, 1880), fill("#8a5430"))
    c.drawRect(_R(1600, 1620, 2240, 1640), fill("#5a3418"))
    c.drawPath(oval(1780, 1600, 90, 22), fill("#c8404a"))
    c.drawPath(oval(1980, 1600, 90, 22), fill("#4a6aa8"))
    c.drawPath(poly([(3560, 1440), (3820, 1440), (3780, 1880), (3600, 1880)]), fill("#8a4a2a"))
    for (x, y, r_) in ((3690, 1230, 190), (3600, 1340, 120), (3780, 1340, 120)):
        c.drawCircle(x, y, r_, fill("#4a8a3a"))
    c.drawRect(_R(0, 1860, W, H), fill("#8a8a86"))
    for x in range(0, W, 260):
        c.drawLine(x, 1880, x - 60, H, stroke("#7a7a76", 4))
    if night:
        _night(c, 0.55)
        glow(c, 3420, 640, 1300, "#ffd890", 0.35)
    _vignette(c, 0.4)
    slots = {"center": _slot(1300, 1880, 1.0), "left": _slot(900, 1880, 1.0), "door": _slot(2880, 1880, 1.0),
             "right": _slot(2880, 1880, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1880)


# =================================================================== 4. upstairs hallway, three doors
def _duck(c, x, y, s_) -> None:
    c.drawPath(rrect(x - s_, y - s_ * 0.6, x + s_, y + s_ * 0.8, s_ * 0.4), fill("#e8b830"))
    c.drawCircle(x + s_ * 0.3, y - s_ * 0.6, s_ * 0.5, fill("#f0c840"))
    c.drawPath(poly([(x + s_ * 0.75, y - s_ * 0.65), (x + s_ * 1.1, y - s_ * 0.55), (x + s_ * 0.75, y - s_ * 0.45)]),
               fill("#e07030"))


def _padlock(c, x, y, s_) -> None:
    c.drawRect(_R(x - s_ * 1.8, y - s_ * 0.35, x + s_ * 0.6, y + s_ * 0.25), fill("#c8a040"))
    c.drawArc(_R(x - s_ * 0.55, y - s_ * 1.2, x + s_ * 0.55, y + s_ * 0.2), 180, 180, False, stroke("#a0a4aa", s_ * 0.2))
    c.drawPath(rrect(x - s_ * 0.75, y - s_ * 0.2, x + s_ * 0.75, y + s_ * 0.9, s_ * 0.2), fill("#d8b040"))
    c.drawCircle(x, y + s_ * 0.3, s_ * 0.14, fill("#4a3010"))


def scene_hanh_lang_tang_tren_ba_cua(tod: str) -> Scene:
    dim = tod == "night"
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1960, "#d8ccb4", seed=9)
    c.drawRect(_R(0, 1380, W, 1404), fill("#a8987a"))
    c.drawRect(_R(0, 1960, W, H), lin_paint((0, 1960), (0, H), ["#4a2e1a", "#2e1c10"]))
    for k, x in enumerate((180, 1420, 2730)):
        _panel_door(c, x, 680, x + 640, 1960, col="#8a5430", knob=k < 2)
        c.drawPath(rrect(x + 230, 740, x + 410, 810, 12), fill("#d8b060"))
        bk.text(c, str(k + 1), x + 320, 776, 52, "#4a3010")
    _duck(c, 2730 + 240, 1180, 70)
    _padlock(c, 2730 + 560, 1300, 80)
    c.drawRect(_R(2200, 760, 2560, 1000), fill("#c8a040"))
    c.drawRect(_R(2220, 780, 2540, 980), fill("#4a7a6a" if not dim else "#2a3a34"))
    c.drawArc(_R(2260, 860, 2500, 1060), 200, 140, False, stroke("#e8f0e8", 6, 0.7))
    c.drawRect(_R(3600, 720, W, 1780), fill("#6a3e22"))
    c.drawRect(_R(3640, 760, W, 1740), fill("#c8dcea" if not dim else "#1a2440"))
    c.drawLine(1140, 460, 1140, 560, stroke("#3a3a3a", 4))
    c.drawPath(rrect(1100, 560, 1180, 690, 30), fill("#f6e8b8"))
    glow(c, 1140, 620, 900, "#ffd890", 0.4 if dim else 0.25)
    if not dim:
        c.drawPath(poly([(3600, 760), (3640, 760), (3000, 2160), (2600, 2160)]), fill("#fff8e0", 0.18))
    c.drawRect(_R(0, 1500, 900, 1540), fill("#5a3a22"))
    for x in range(40, 900, 150):
        c.drawRect(_R(x, 1540, x + 40, H), fill("#4a2e18"))
    if dim:
        _night(c, 0.45, "#1a120a")
        glow(c, 1140, 620, 1300, "#ffd890", 0.3)
    _vignette(c, 0.45)
    slots = {"center": _slot(1300, 1960, 1.0), "left": _slot(600, 1960, 1.0), "right": _slot(2500, 1960, 1.0),
             "door3": _slot(3050, 1960, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1960)


# =================================================================== 5. storage room
def scene_phong_kho_ke_hop(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1960, "#e2d6bc", seed=11)
    c.drawPath(poly([(0, 0), (W, 0), (W, 120), (0, 620)]), fill("#7a5032"))
    for k in range(12):
        x = k * 340
        c.drawLine(x, 0, x, 620 - x * 500 / W, stroke("#5a3620", 6))
    c.drawLine(2180, 300, 2180, 480, stroke("#3a3a3a", 4))
    c.drawCircle(2180, 520, 46, fill("#f8f2dc"))
    glow(c, 2180, 520, 1200, "#fff0c8", 0.35)
    c.drawRect(_R(180, 760, 640, 1100), fill("#8a5a34"))
    c.drawRect(_R(206, 786, 614, 1074), fill("#e8dcc0"))
    for k in range(8):
        c.drawLine(206, 810 + k * 34, 614, 810 + k * 34, stroke("#b0a080", 6))
    c.drawPath(poly([(640, 0), (W, 0), (900, 1960), (0, 1960)]), fill("#fff8e0", 0.08))
    sl, sr = 1200, 2000
    for x in (sl, sr):
        c.drawRect(_R(x - 14, 600, x + 14, 1960), fill("#6a4024"))
    rng = random.Random(5)
    for i, y in enumerate((700, 1040, 1380, 1720)):
        c.drawRect(_R(sl, y, sr, y + 22), fill("#6a4024"))
        x = sl + 20
        while x < sr - 140:
            bw, bh = rng.uniform(120, 220), rng.uniform(110, 200)
            if rng.random() < 0.8:
                c.drawRect(_R(x, y - bh, x + bw, y), fill(rng.choice(["#a8845a", "#b8946a", "#9a7650"])))
                c.drawLine(x, y - bh * 0.55, x + bw, y - bh * 0.55, stroke("#7a5a3a", 4))
            x += bw + rng.uniform(30, 120)
    c.drawRect(_R(2520, 1260, 3200, 1300), fill("#9a6434"))
    c.drawRect(_R(2550, 1300, 3170, 1960), fill("#8a5430"))
    for k in range(4):
        y = 1320 + k * 158
        c.drawPath(rrect(2580, y, 3140, y + 140, 8), stroke("#5a3418", 8))
        c.drawPath(rrect(2800, y + 56, 2920, y + 80, 8), fill("#d8b050"))
    c.drawPath(rrect(2560, 1740, 3160, 1760, 4), fill("#1a0e08"))
    sx, sy = 640.0, 1960.0
    p = skia.Path()
    p.moveTo(sx - 220, sy)
    p.cubicTo(sx - 240, sy - 300, sx - 140, sy - 520, sx, sy - 540)
    p.cubicTo(sx + 140, sy - 520, sx + 240, sy - 300, sx + 220, sy)
    p.close()
    c.drawPath(p, fill("#eeeae0"))
    bk.text(c, "JASMINE", sx, sy - 260, 50, "#3a7a4a")
    bk.text(c, "RICE", sx, sy - 200, 50, "#3a7a4a")
    for x in (60, 120):
        c.drawPath(rrect(x - 26, 1300, x + 26, 1960, 26), fill("#c8a070"))
    c.drawRect(_R(0, 1960, W, H), lin_paint((0, 1960), (0, H), ["#6a5a48", "#4a3e30"]))
    for _ in range(50):
        c.drawCircle(rng.uniform(0, W), rng.uniform(200, 1900), rng.uniform(2, 5), fill("#fff8e0", 0.5))
    _vignette(c, 0.45)
    slots = {"center": _slot(1700, 1960, 1.0), "left": _slot(900, 1960, 1.0), "drawers": _slot(2350, 1960, 1.0),
             "right": _slot(3400, 1960, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1960)


# =================================================================== 6. attic under the rafters
def scene_gac_mai_xa_go(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    c.drawRect(_R(0, 0, W, 1500), fill("#140c08"))
    for k in range(-14, 15):
        c.drawLine(W / 2 + k * 150, 1500, W / 2 + k * 420, -100, stroke("#4a3020", 26))
    for k in range(9):
        y = 1500 - k * k * 22 - k * 60
        c.drawLine(0, y, W, y, stroke("#4a3020", 22))
    rng = random.Random(3)
    for _ in range(40):
        x, y = rng.uniform(0, W), rng.uniform(0, 1450)
        c.drawLine(x, y, x + 40, y, stroke("#d8c8a0", 4, 0.6))
    glow(c, 3200, 100, 900, "#fff0c0", 0.45)
    c.drawPath(poly([(3080, 120), (3140, 120), (2300, 1500), (2000, 1500)]), fill("#fff0c8", 0.16))
    c.drawPath(poly([(1140, 380), (1180, 380), (1360, 1480), (1080, 1480)]), fill("#fff0c8", 0.08))
    for _ in range(30):
        c.drawCircle(rng.uniform(2000, 3300), rng.uniform(150, 1450), rng.uniform(3, 7), fill("#fff8e0", 0.6))
    c.drawRect(_R(0, 1480, W, H), lin_paint((0, 1480), (0, H), ["#4a3020", "#2e1c10"]))
    for y in range(1520, H, 90):
        c.drawLine(0, y, W, y, stroke("#3a2414", 4))
    c.drawPath(poly([(600, 1180), (860, 1140), (900, 1480), (640, 1500)]), fill("#8a5430"))
    c.drawPath(poly([(632, 1210), (836, 1178), (868, 1450), (668, 1470)]), fill("#e8dcb8"))
    c.drawCircle(752, 1260, 44, fill("#e8b890"))
    c.drawPath(oval(752, 1222, 60, 30), fill("#2a1a10"))
    c.drawRect(_R(700, 1310, 800, 1440), fill("#e8c040"))
    c.drawPath(rrect(3180, 1080, 3820, 1640, 26), fill("#7a2a2a"))
    for x in range(3220, 3820, 90):
        c.drawLine(x, 1100, x, 1620, stroke("#6a2222", 6))
    c.drawPath(rrect(3420, 1030, 3580, 1080, 10), stroke("#5a1a1a", 12))
    c.drawPath(oval(3500, 1090, 330, 46), fill("#b8a8d8"))
    c.save()
    c.rotate(14, 3330, 1200)
    c.drawRect(_R(3270, 1150, 3420, 1250), fill("#f6f4ee"))
    bk.text(c, "TAG", 3345, 1215, 44, "#2a3a8a")
    c.restore()
    _vignette(c, 0.55)
    slots = {"center": _slot(1900, 1880, 0.95), "left": _slot(1100, 1880, 0.95), "right": _slot(2700, 1880, 0.95)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1880)


# =================================================================== 7. village road: fruit cart, spirit house
def _poles_wires(c, xs, top, bottom, sag=60) -> None:
    for x in xs:
        c.drawRect(_R(x - 14, top, x + 14, bottom), fill("#a89a8a"))
        for dy in (40, 110):
            c.drawRect(_R(x - 90, top + dy, x + 90, top + dy + 14), fill("#8a7a6a"))
    for k, dy in enumerate((60, 90, 120, 200, 230)):
        for a, b in zip(xs, xs[1:]):
            p = skia.Path()
            p.moveTo(a, top + dy)
            p.quadTo((a + b) / 2, top + dy + sag + k * 6, b, top + dy)
            c.drawPath(p, stroke("#2a2a2a", 4))


def _spirit_house(c, x, base, s_=1.0) -> None:
    c.drawRect(_R(x - 8 * s_, base - 360 * s_, x + 8 * s_, base), fill("#c8a060"))
    c.drawRect(_R(x - 120 * s_, base - 380 * s_, x + 120 * s_, base - 360 * s_), fill("#b07a40"))
    c.drawRect(_R(x - 90 * s_, base - 560 * s_, x + 90 * s_, base - 380 * s_), fill("#f2d070"))
    c.drawRect(_R(x - 30 * s_, base - 520 * s_, x + 30 * s_, base - 380 * s_), fill("#4a2a18"))
    c.drawPath(poly([(x - 130 * s_, base - 540 * s_), (x, base - 680 * s_), (x + 130 * s_, base - 540 * s_)]), fill("#c8352e"))
    c.drawLine(x, base - 680 * s_, x, base - 740 * s_, stroke("#e8c040", 6 * s_))
    for k in range(-2, 3):
        c.drawRect(_R(x + k * 34 * s_ - 6 * s_, base - 410 * s_, x + k * 34 * s_ + 6 * s_, base - 380 * s_), fill("#e0302a"))


def _fruit_cart(c, x, base, bk, label="FRESH FRUIT") -> None:
    c.drawLine(x + 280, base - 640, x + 280, base - 1300, stroke("#d8d0c0", 8))
    c.drawPath(poly([(x - 220, base - 1220), (x + 280, base - 1380), (x + 780, base - 1220)]), fill("#3a6ac8"))
    for k in range(4):
        cx = x - 140 + k * 260
        c.drawArc(_R(cx - 80, base - 1290, cx + 80, base - 1170), 180, 180, True, fill("#f0c840"))
    c.drawRect(_R(x, base - 600, x + 560, base - 380), fill("#2a8a5a"))
    c.drawRect(_R(x + 20, base - 860, x + 540, base - 600), fill("#e8f2f2", 0.55))
    c.drawRect(_R(x + 20, base - 860, x + 540, base - 600), stroke("#c8d8d8", 6))
    rng = random.Random(8)
    for _ in range(14):
        fx, fy = rng.uniform(x + 60, x + 500), rng.uniform(base - 700, base - 630)
        c.drawPath(oval(fx, fy, 28, 22), fill(rng.choice(["#e8b830", "#8ac040", "#f08a30", "#e8d040"])))
        c.drawLine(fx, fy, fx, fy - 70, stroke("#d8b860", 5))
    c.drawPath(rrect(x + 110, base - 560, x + 450, base - 440, 10), fill("#f6f2e8"))
    bk.text(c, label, x + 280, base - 500, 44, "#c8352e")
    for wx in (x + 100, x + 460):
        c.drawCircle(wx, base - 120, 120, fill("#1e1e22"))
        c.drawCircle(wx, base - 120, 70, fill("#b0b4ba"))
        for k in range(8):
            a = math.radians(k * 45)
            c.drawLine(wx, base - 120, wx + math.cos(a) * 66, base - 120 + math.sin(a) * 66, stroke("#7a7e84", 5))


def _stool_red(c, x, base, h=300, col="#d83a30") -> None:
    c.drawPath(poly([(x - 120, base - h), (x + 120, base - h), (x + 150, base), (x + 90, base), (x + 40, base - h + 70),
                     (x - 40, base - h + 70), (x - 90, base), (x - 150, base)]), fill(col))
    c.drawPath(rrect(x - 135, base - h - 14, x + 135, base - h + 20, 10), fill(shade(col, 0.1)))


def scene_duong_lang_xe_trai_cay(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    vgrad(c, 0, 0, W, 1700, ["#a8cce4", "#c8dcea", "#dfe8ea"])
    for (x, y, rx) in ((1700, 120, 420), (3100, 300, 380), (900, 260, 300)):
        c.drawPath(oval(x, y, rx, 70), fill("#f2f6f8", 0.85))
    for x in range(-100, W, 640):
        c.drawPath(poly([(x, 1200), (x + 260, 1060), (x + 520, 1200)]), fill("#c8a49a"))
        c.drawRect(_R(x + 30, 1200, x + 490, 1640), fill("#d8d4cc", 0.85))
    for k in range(10):
        c.drawCircle(160 + k * 420, 1460, 210, fill("#6a9a5a", 0.9))
    c.drawRect(_R(0, 1600, W, 1860), fill("#d8d0c0"))
    for x in range(0, W, 300):
        c.drawPath(oval(x + 120, 1720, 90, 30), fill("#c8bea8"))
    c.drawRect(_R(0, 1840, W, 1880), fill("#b8ae98"))
    _poles_wires(c, (200, 1680, 3300), 820, 1880)
    _spirit_house(c, 760, 1880, 0.9)
    c.drawPath(rrect(2560, 1000, 3260, 1140, 14), fill("#2e6a46"))
    bk.text(c, "LOTUS VILLAGE", 2910, 1090, 64, "#ffffff")
    c.drawLine(2910, 1140, 2910, 1880, stroke("#e8e4dc", 30))
    _fruit_cart(c, 1300, 1880, bk)
    _stool_red(c, 2260, 1880)
    c.drawPath(rrect(2380, 1640, 2560, 1880, 6), fill("#e8eaec"))
    c.drawRect(_R(0, 1880, W, H), lin_paint((0, 1880), (0, H), ["#3a3c40", "#2a2c30"]))
    c.drawRect(_R(1700, 1890, 1900, 1920), fill("#1a1a1a"))
    rng = random.Random(4)
    for _ in range(60):
        x = rng.uniform(0, W)
        c.drawLine(x, 1880, x + 20, 1860, stroke("#5a8a3a", 4, 0.7))
    c.drawPath(oval(300, 1850, 180, 46), fill("#c8a070"))
    c.drawCircle(450, 1820, 40, fill("#c8a070"))
    c.drawPath(poly([(430, 1790), (450, 1750), (468, 1790)]), fill("#c8a070"))
    _vignette(c, 0.3)
    slots = {"center": _slot(1000, 1880, 0.85), "left": _slot(500, 1880, 0.85), "vendor": _slot(2050, 1880, 0.85),
             "stool": _slot(2200, 1880, 0.85, pose="sit"), "right": _slot(3500, 1880, 0.85)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1880)


# =================================================================== 8. two-storey house by the lotus pond
def _house_2f(c, l, t, w, h, night=False) -> None:
    wall = "#e8d8bc" if not night else "#8a8a9a"
    c.drawRect(_R(l, t, l + w, t + h), fill(wall))
    for x in (l + w * 0.18, l + w * 0.42, l + w * 0.78):
        c.drawLine(x, t + 40, x + 6, t + h * 0.35, stroke(shade(wall, -0.2), 4))
    c.drawPath(poly([(l - 60, t), (l + w * 0.15, t - h * 0.42), (l + w * 0.85, t - h * 0.42), (l + w + 60, t)]),
               fill("#c8583a" if not night else "#6a4a48"))
    c.drawRect(_R(l + w * 0.44, t - h * 0.3, l + w * 0.56, t - h * 0.2), fill("#5a5a5a"))
    for k in range(5):
        y = t - h * 0.29 + k * h * 0.02
        c.drawLine(l + w * 0.45, y, l + w * 0.55, y, stroke("#c8c8c8", 3))
    c.drawRect(_R(l, t + h * 0.48, l + w, t + h * 0.5), fill(shade(wall, -0.15)))
    win = "#5a3a22"
    for i, (fx, fy) in enumerate(((0.12, 0.12), (0.43, 0.12), (0.74, 0.12), (0.12, 0.6), (0.74, 0.6))):
        x, y = l + w * fx, t + h * fy
        c.drawRect(_R(x, y, x + w * 0.14, y + h * 0.26), fill(win))
        for k in range(8):
            c.drawLine(x + 6, y + 14 + k * h * 0.03, x + w * 0.14 - 6, y + 14 + k * h * 0.03, stroke(shade(win, 0.2), 4))
        c.drawLine(x + w * 0.07, y, x + w * 0.07, y + h * 0.26, stroke(shade(win, -0.2), 4))
        if i == 2:
            c.drawRect(_R(x + 6, y + 6, x + w * 0.14 - 6, y + h * 0.26 - 6), fill("#2a1e1e"))
            c.drawPath(poly([(x + 6, y + 6), (x + w * 0.06, y + 6), (x + w * 0.03, y + h * 0.26)]), fill("#e8a0b0"))
            c.drawPath(poly([(x + w * 0.14 - 6, y + 6), (x + w * 0.08, y + 6), (x + w * 0.11, y + h * 0.26)]), fill("#e8a0b0"))
    c.drawRect(_R(l + w * 0.4, t + h * 0.38, l + w * 0.6, t + h * 0.4), fill(shade(wall, -0.25)))
    for k in range(10):
        x = l + w * 0.4 + k * w * 0.02
        c.drawLine(x, t + h * 0.4, x, t + h * 0.48, stroke(shade(wall, -0.25), 6))
    dx = l + w * 0.47
    c.drawRect(_R(dx, t + h * 0.62, dx + w * 0.1, t + h), fill("#8a5a30"))
    c.drawCircle(dx + w * 0.085, t + h * 0.82, 8, fill("#d8b050"))
    c.drawRect(_R(dx + w * 0.13, t + h * 0.66, dx + w * 0.145, t + h * 0.72), fill("#f2ecd8"))
    c.drawRect(_R(l - 20, t + h - 10, l + w + 20, t + h + 16), fill("#6a6a6a"))
    if night:
        glow(c, dx + w * 0.05, t + h * 0.72, w * 0.25, "#ffd890", 0.55)


def _lotus_pond(c, t, b, seed=5, night=False) -> None:
    c.drawRect(_R(0, t, W, b), lin_paint((0, t), (0, b), ["#2a4a4a", "#1e3436"] if not night else ["#141e26", "#0e1418"]))
    rng = random.Random(seed)
    for _ in range(55):
        x, y = rng.uniform(-100, W + 100), rng.uniform(t + 40, b)
        r_ = 50 + (y - t) / (b - t) * 160
        c.drawPath(oval(x, y, r_, r_ * 0.4), fill("#3e6a3a" if not night else "#24402a"))
        c.drawPath(poly([(x, y), (x + r_ * 0.5, y - r_ * 0.12), (x + r_ * 0.5, y + r_ * 0.12)]),
                   fill("#2a4a4a" if not night else "#141e26"))
    for _ in range(14):
        x, y = rng.uniform(0, W), rng.uniform(t + 80, b)
        k = 0.5 + (y - t) / (b - t)
        for d in (-1, 0, 1):
            c.drawPath(poly([(x + d * 26 * k, y), (x + d * 40 * k, y - 90 * k), (x + d * 6 * k, y - 20 * k)]),
                       fill("#e8a0b8" if not night else "#8a6a7a"))
        c.drawLine(x, y, x, y + 80 * k, stroke("#3a5a30", 5))


def scene_nha_hai_tang_ao_sen(tod: str) -> Scene:
    night = tod == "night"
    s = new_surface()
    c = s.getCanvas()
    if night:
        vgrad(c, 0, 0, W, 1300, ["#0e1428", "#1a2440", "#222c48"])
        c.drawCircle(3260, 240, 80, fill("#e8ecf2"))
        c.drawCircle(3290, 220, 74, fill("#1a2440"))
        rng = random.Random(1)
        for _ in range(60):
            c.drawCircle(rng.uniform(0, W), rng.uniform(0, 900), rng.uniform(2, 4), fill("#ffffff", 0.6))
    elif tod == "dusk":
        vgrad(c, 0, 0, W, 1300, ["#c87a7a", "#f0a070", "#f6c088"])
        for (x, y, rx) in ((900, 220, 700), (3000, 160, 600)):
            c.drawPath(oval(x, y, rx, 70), fill("#e88a80", 0.6))
    else:
        vgrad(c, 0, 0, W, 1300, ["#a8cce4", "#c8dcea"])
    c.drawRect(_R(0, 1000, W, 1120), fill("#6a6a8a" if tod != "day" else "#a8b4a8"))
    for x, w_ in ((3300, 260), (3620, 200)):
        c.drawPath(poly([(x, 1120), (x + 30, 840), (x + w_, 860), (x + w_, 1120)]), fill("#7a6a7a", 0.7))
    c.drawRect(_R(0, 1100, W, 1560), fill("#4a7a3a" if not night else "#1e3420"))
    _house_2f(c, 1180, 420, 1480, 1080, night=night)
    c.drawPath(poly([(1820, 1500), (1960, 1500), (2040, 1580), (1760, 1580)]), fill("#a8a29a"))
    c.drawLine(360, 1700, 520, 600, stroke("#5a4030", 44))
    for (x, y, r_) in ((200, 420, 280), (520, 300, 300), (760, 480, 240), (380, 640, 220), (880, 260, 200)):
        c.drawCircle(x, y, r_, fill("#3e6a34" if not night else "#16281a"))
    _spirit_house(c, 980, 1540, 0.6)
    c.drawRect(_R(3480, 560, 3500, 1500), fill("#8a7a6a"))
    for dy in (600, 640):
        c.drawLine(3300, dy, W, dy - 40, stroke("#2a2a2a", 3))
    _lotus_pond(c, 1560, H, night=night)
    c.drawRect(_R(1880, 1580, 1960, H), fill("#ffd890", 0.12 if night else 0.0))
    if tod == "dusk":
        c.drawRect(_R(0, 0, W, H), fill("#ff9a60", 0.08))
    _vignette(c, 0.4)
    slots = {"center": _slot(1700, 1500, 0.42), "left": _slot(1350, 1500, 0.42), "door": _slot(1960, 1500, 0.42),
             "right": _slot(2400, 1500, 0.42)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1500)


# =================================================================== 9. gate 99/7
def scene_cong_nha_99(tod: str) -> Scene:
    dusk = tod == "dusk"
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    if dusk:
        vgrad(c, 0, 0, W, 1300, ["#9a6a8a", "#f09a70", "#f6c088"])
    else:
        vgrad(c, 0, 0, W, 1300, ["#a8cce4", "#d0e0ea"])
    c.drawRect(_R(0, 1200, W, 1460), fill("#4a7a3a"))
    _house_2f(c, 1820, 560, 1080, 820)
    c.drawLine(1500, 1460, 1560, 600, stroke("#5a4030", 40))
    for (x, y, r_) in ((1100, 640, 240), (1500, 480, 280), (1900, 560, 240), (1300, 800, 200), (2200, 760, 200)):
        c.drawCircle(x, y, r_, fill("#3e7a3a" if not dusk else "#3a5a30"))
    _lotus_pond(c, 1380, 1520)
    c.drawRect(_R(0, 1500, W, 1980), lin_paint((0, 1500), (0, 1980), ["#e2d8c4", "#d2c8b0"]))
    for x in range(100, W, 520):
        c.drawLine(x, 1600, x + 20, 1900, stroke("#b8ae98", 6))
    for x in (1180, 2460):
        c.drawRect(_R(x, 1060, x + 160, 1980), fill("#b8563a"))
        for y in range(1080, 1980, 40):
            c.drawLine(x, y, x + 160, y, stroke("#9a4430", 3))
        c.drawPath(poly([(x - 20, 1060), (x + 80, 960), (x + 180, 1060)]), fill("#f2e8d4"))
    for gx0, gx1 in ((1340, 1900), (1900, 2460)):
        top = 1220
        p = skia.Path()
        p.moveTo(gx0, top + 60)
        p.quadTo((gx0 + gx1) / 2, top - 60, gx1, top + 60)
        c.drawPath(p, stroke("#1e1e22", 12))
        for x in range(gx0 + 20, gx1, 36):
            c.drawLine(x, top + 30, x, 1960, stroke("#1e1e22", 8))
            c.drawPath(poly([(x - 10, top + 30), (x, top - 4), (x + 10, top + 30)]), fill("#1e1e22"))
        c.drawLine(gx0, 1900, gx1, 1900, stroke("#1e1e22", 10))
        c.drawCircle((gx0 + gx1) / 2, 1560, 130, stroke("#1e1e22", 8))
    c.drawPath(rrect(2480, 1260, 2620, 1320, 6), fill("#f2ecd8"))
    bk.text(c, "99/7", 2550, 1300, 40, "#3a2a1c")
    c.drawRect(_R(2490, 1420, 2610, 1500), fill("#c8352e"))
    c.drawRect(_R(0, 1980, W, H), fill("#2e3034"))
    if dusk:
        c.drawRect(_R(0, 0, W, H), fill("#ff9a60", 0.08))
    _vignette(c, 0.35)
    slots = {"center": _slot(1700, 1980, 0.85), "left": _slot(800, 1980, 0.85), "gate": _slot(2150, 1960, 0.85),
             "right": _slot(3000, 1980, 0.85)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1980)


# =================================================================== 10. cafe counter at night
def scene_quay_ca_phe_dem(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    c.drawRect(_R(0, 0, W, 1560), fill("#3a2a20"))
    for x in range(0, W, 110):
        c.drawLine(x, 0, x, 1560, stroke("#2a1e16", 6))
    for x in (930, 1920, 2860):
        c.drawLine(x, 0, x, 60, stroke("#2a2a2a", 4))
        c.drawPath(oval(x, 100, 40, 50), fill("#f6e8b8"))
        glow(c, x, 120, 500, "#ffd890", 0.35)
    c.drawPath(rrect(540, 200, 1780, 870, 20), fill("#7a5030"))
    c.drawRect(_R(570, 230, 1750, 840), fill("#1e2a26"))
    bk.text(c, "MENU", 1160, 330, 76, "#e8e4dc")
    for i in range(6):
        y = 420 + i * 66
        c.drawPath(rrect(640, y, 640 + 300 - (i % 3) * 40, y + 18, 9), fill("#8a8e88"))
        c.drawPath(rrect(1220, y, 1520 - (i % 2) * 50, y + 18, 9), fill("#8a8e88"))
        c.drawPath(rrect(1580, y, 1650, y + 18, 9), fill("#c8a850"))
    for y in (620, 960):
        c.drawRect(_R(2000, y, 2640, y + 22), fill("#6a4426"))
    rng = random.Random(6)
    for i, y in enumerate((620, 960)):
        x = 2030
        while x < 2600:
            h = rng.uniform(80, 200)
            c.drawPath(rrect(x, y - h, x + 70, y, 10), fill("#d8dce0", 0.55))
            c.drawRect(_R(x + 6, y - h * 0.7, x + 64, y - 4), fill("#7a4a24"))
            x += 100
    c.drawPath(poly([(2480, 600), (2420, 380), (2470, 420), (2500, 300), (2530, 420), (2580, 360), (2540, 600)]),
               fill("#4a8a4a"))
    c.drawPath(poly([(2470, 600), (2560, 600), (2540, 520), (2490, 520)]), fill("#d8784a"))
    c.drawRect(_R(2740, 220, W, 1300), fill("#2a2420"))
    c.drawRect(_R(2780, 260, W, 1260), lin_paint((0, 260), (0, 1260), ["#1a2a4a", "#22345a"]))
    for _ in range(26):
        c.drawCircle(rng.uniform(2800, W), rng.uniform(600, 1200), rng.uniform(20, 60), fill(rng.choice(["#ffd27a", "#8ab8ff", "#f2e8c8"]), 0.35))
    c.save()
    c.scale(-1, 1)
    bk_m = _Bake()
    bk_m.text(c, "BEAN HOUSE", -3420, 420, 90, "#c8ccd4", a=0.35)
    c.restore()
    mx, my = 180.0, 1560.0
    c.drawPath(rrect(mx, my - 800, mx + 900, my, 30), lin_paint((mx, 0), (mx + 900, 0), ["#b8bec6", "#e2e6ea", "#a8aeb6"]))
    c.drawPath(rrect(mx + 30, my - 700, mx + 870, my - 590, 14), fill("#c8352e"))
    bk.text(c, "BEAN HOUSE", mx + 450, my - 625, 60, "#ffffff")
    c.drawPath(rrect(mx + 40, my - 960, mx + 860, my - 800, 20), fill("#e8eaee"))
    for k in range(4):
        c.drawPath(poly([(mx + 90 + k * 200, my - 960), (mx + 190 + k * 200, my - 960), (mx + 170 + k * 200, my - 1020),
                         (mx + 110 + k * 200, my - 1020)]), fill("#f6f6f8"))
    for gx in (mx + 220, mx + 640):
        c.drawPath(rrect(gx - 70, my - 520, gx + 70, my - 450, 10), fill("#2a2a2e"))
        c.drawLine(gx + 40, my - 470, gx + 240, my - 420, stroke("#2a2a2e", 18))
        c.drawPath(poly([(gx - 50, my - 220), (gx + 50, my - 220), (gx + 40, my - 120), (gx - 40, my - 120)]), fill("#f6f6f8"))
    c.drawCircle(mx + 430, my - 380, 60, fill("#f2f2f2"))
    c.drawCircle(mx + 430, my - 380, 60, stroke("#3a3a3a", 6))
    c.drawLine(mx + 430, my - 380, mx + 450, my - 420, stroke("#c8352e", 5))
    c.drawPath(poly([(1220, my - 520), (1380, my - 520), (1400, my - 420), (1360, my), (1240, my), (1200, my - 420)]),
               fill("#2a2a2e"))
    c.drawPath(poly([(1240, my - 500), (1360, my - 500), (1370, my - 360), (1230, my - 360)]), fill("#5a3018"))
    c.drawPath(rrect(2400, my - 260, 2560, my - 10, 14), fill("#d8dce0", 0.6))
    c.drawRect(_R(2410, my - 120, 2550, my - 14), fill("#4a8a4a", 0.8))
    bk.text(c, "TIP", 2480, my - 170, 44, "#c8a040")
    c.save()
    c.rotate(-8, 3020, my - 140)
    c.drawPath(rrect(2860, my - 260, 3180, my - 30, 14), fill("#1e3a6a"))
    for k in range(3):
        c.drawLine(2900, my - 200 + k * 50, 3120 - k * 40, my - 200 + k * 50, stroke("#8ab0e0", 5))
    c.restore()
    c.drawPath(oval(3560, my - 10, 260, 30), fill("#e8eaee"))
    c.drawRect(_R(3400, my - 200, 3720, my - 20), fill("#5a2e1a"))
    c.drawRect(_R(3400, my - 200, 3720, my - 170), fill("#f6f2ec"))
    p = skia.Path()
    p.moveTo(3340, my - 10)
    p.cubicTo(3340, my - 420, 3780, my - 420, 3780, my - 10)
    c.drawPath(p, fill("#e8f0f6", 0.25))
    c.drawPath(p, stroke("#c8d4de", 5))
    c.drawCircle(3560, my - 330, 22, fill("#c8d4de"))
    c.drawRect(_R(0, my, W, my + 50), fill("#c8a07a"))
    c.drawRect(_R(0, my + 50, W, H), lin_paint((0, my), (0, H), ["#3a2418", "#24160e"]))
    for x in range(0, W, 120):
        c.drawLine(x, my + 60, x, H, stroke("#2a1a10", 5))
    _vignette(c, 0.45)
    slots = {"counter": _slot(1920, 1760, 1.05, clip_bottom=1560), "center": _slot(1920, 1760, 1.05, clip_bottom=1560)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1760)


# =================================================================== 11. dialysis room
def scene_phong_chay_than(tod: str) -> Scene:
    night = tod == "night"
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1700, "#c8dcd2" if not night else "#3a4a46", seed=13)
    c.drawRect(_R(0, 1700, W, H), fill("#c8ccc8" if not night else "#2a2e2c"))
    c.drawRect(_R(0, 0, W, 60), fill("#e8ecec"))
    c.drawRect(_R(0, 1180, W, 1200), fill("#b0c4bc" if not night else "#2a3632"))
    for x, col in ((0, "#a8c0e0"), (3720, "#d0c0e0")):
        c.drawRect(_R(x, 60, x + 160, 1900), fill(col if not night else shade(col, -0.5)))
        for k in range(6):
            c.drawLine(x + 20 + k * 24, 60, x + 20 + k * 24, 1900, stroke(shade(col, -0.15), 4))
    _window_blinds(c, 260, 180, 1160, 980, night=night, curtain=False)
    c.drawPath(rrect(2100, 480, 2720, 640, 16), fill("#eef0f0"))
    for k, col in enumerate(("#3a8a4a", "#f2f2f2", "#2a3a8a", "#c8352e")):
        x = 2180 + k * 150
        if k == 3:
            c.drawRect(_R(x - 40, 530, x + 70, 590), fill(col))
        else:
            c.drawCircle(x, 560, 40, fill(col))
            c.drawCircle(x, 560, 40, stroke("#b0b4b8", 4))
    _wall_clock(c, 3040, 270, 100, rim="#3a3a3a")
    c.drawLine(2960, 360, 2960, 1940, stroke("#b0b4ba", 12))
    c.drawLine(2900, 360, 3020, 360, stroke("#b0b4ba", 10))
    c.drawPath(rrect(2940, 380, 2980, 560, 18), fill("#e8f0f4", 0.8))
    mx = 3180
    c.drawPath(rrect(mx, 600, mx + 470, 2000, 30), fill("#e8ecee"))
    c.drawPath(rrect(mx + 40, 640, mx + 430, 900, 16), fill("#1e3a4a"))
    bk.text(c, "QB 250", mx + 160, 720, 46, "#8ae0b0")
    bk.text(c, "UF 1.8 L", mx + 160, 790, 30, "#c8e0f0")
    bk.text(c, "-142", mx + 360, 860, 44, "#e8c040")
    c.drawCircle(mx + 150, 1060, 90, stroke("#c8352e", 14))
    c.drawCircle(mx + 150, 1060, 70, fill("#e8ecee"))
    for k in range(3):
        a = math.radians(k * 120 + 30)
        c.drawLine(mx + 150, 1060, mx + 150 + math.cos(a) * 70, 1060 + math.sin(a) * 70, stroke("#4a4a4a", 12))
    c.drawPath(rrect(mx + 330, 980, mx + 380, 1300, 22), fill("#f2f2f2"))
    c.drawRect(_R(mx + 338, 1010, mx + 372, 1080), fill("#3a6ac8"))
    c.drawRect(_R(mx + 338, 1080, mx + 372, 1280), fill("#c8352e"))
    for k, col in enumerate(("#3aa04a", "#e8b030", "#e0402a")):
        c.drawCircle(mx + 90 + k * 80, 1380, 24, fill(col))
    for k in range(2):
        c.drawPath(rrect(mx + 100 + k * 160, 1500, mx + 200 + k * 160, 1680, 20), fill("#f6f6f6"))
    c.drawPath(rrect(mx - 20, 1960, mx + 500, 2010, 10), fill("#5a5e66"))
    c.drawPath(rrect(380, 1300, 960, 1940, 10), fill("#ece4d0" if not night else "#6a6658"))
    c.drawRect(_R(380, 1300, 960, 1340), fill("#f6eedc" if not night else "#7a7464"))
    c.drawPath(rrect(450, 1150, 560, 1300, 10), fill("#dce8ee", 0.6))
    c.drawPath(rrect(620, 1200, 700, 1300, 10), fill("#c8d8e0", 0.6))
    c.drawLine(800, 1300, 800, 1080, stroke("#c8a040", 8))
    c.drawPath(poly([(740, 880), (860, 880), (800, 1080)]), fill("#f6e8b8"))
    if night:
        glow(c, 800, 1000, 700, "#ffd890", 0.4)
    c.drawPath(rrect(1240, 1100, 2700, 1220, 30), fill("#f2f2f2" if not night else "#9a9ea2"))
    c.drawPath(rrect(1300, 1180, 2640, 1460, 30), fill("#f6f6f6" if not night else "#a8acb0"))
    c.drawPath(rrect(1500, 1230, 2400, 1340, 40), fill("#e8eef0" if not night else "#8a9094"))
    c.drawPath(poly([(1100, 1560), (2860, 1560), (2920, H), (1040, H)]), fill("#7a9ac8" if not night else "#3a4a6a"))
    for k in range(10):
        x = 1200 + k * 170
        c.drawArc(_R(x - 30, 1600, x + 60, 2200), 160, 60, False, stroke("#5a7aa8" if not night else "#2a3a5a", 6))
    c.drawPath(rrect(1060, 1520, 2900, 1580, 26), fill("#a8bee0" if not night else "#4a5a7a"))
    if night:
        _night(c, 0.3)
    _vignette(c, 0.35)
    slots = {"bed": _slot(1960, 1700, 1.0, clip_bottom=1540), "center": _slot(1960, 1700, 1.0, clip_bottom=1540),
             "visitor": _slot(1000, 2160, 1.1), "left": _slot(1000, 2160, 1.1)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=2160)


LIBRARY_SCENES = {
    "phong_khach_sofa_ke_sach": scene_phong_khach_sofa_ke_sach,
    "bep_nha_tu_lanh": scene_bep_nha_tu_lanh,
    "hien_nha_long_chim": scene_hien_nha_long_chim,
    "hanh_lang_tang_tren_ba_cua": scene_hanh_lang_tang_tren_ba_cua,
    "phong_kho_ke_hop": scene_phong_kho_ke_hop,
    "gac_mai_xa_go": scene_gac_mai_xa_go,
    "duong_lang_xe_trai_cay": scene_duong_lang_xe_trai_cay,
    "nha_hai_tang_ao_sen": scene_nha_hai_tang_ao_sen,
    "cong_nha_99": scene_cong_nha_99,
    "quay_ca_phe_dem": scene_quay_ca_phe_dem,
    "phong_chay_than": scene_phong_chay_than,
}

LIBRARY_TAGS = {
    "phong_khach_sofa_ke_sach": ["phòng khách", "sofa", "kệ sách", "đèn cây", "tivi cũ", "đồng hồ", "cửa sổ", "nhà",
                                 "living room", "sofa", "bookshelf", "floor lamp", "old tv", "wall clock"],
    "bep_nha_tu_lanh": ["bếp", "tủ lạnh", "giấy dán tủ lạnh", "lịch", "chảo treo", "bồn rửa", "tủ bếp", "nhà",
                        "kitchen", "fridge", "note on fridge", "calendar", "hanging pans", "sink"],
    "hien_nha_long_chim": ["hiên nhà", "cửa trước", "lồng chim", "chim sáo", "số nhà", "đèn tường", "chậu cây",
                           "front porch", "front door", "birdcage", "myna", "house number", "wall lamp"],
    "hanh_lang_tang_tren_ba_cua": ["hành lang", "tầng trên", "ba cửa phòng", "phòng số 3", "ổ khoá", "hình con vịt",
                                   "upstairs hallway", "three doors", "locked door", "padlock", "room 3"],
    "phong_kho_ke_hop": ["phòng kho", "kệ", "thùng các tông", "tủ ngăn kéo", "bao gạo", "bóng đèn",
                         "storage room", "shelves", "boxes", "chest of drawers", "rice sack"],
    "gac_mai_xa_go": ["gác mái", "xà gỗ", "tia sáng", "bụi", "va li", "khung ảnh", "attic", "rafters", "light beams",
                      "dust", "suitcase", "photo frame"],
    "duong_lang_xe_trai_cay": ["đường làng", "đầu ngõ", "xe trái cây", "miếu thờ", "cột điện", "ghế nhựa đỏ", "biển làng",
                               "village road", "fruit cart", "spirit house", "power poles", "plastic stool", "village sign"],
    "nha_hai_tang_ao_sen": ["nhà hai tầng", "nhà cũ", "ao sen", "hoa sen", "cây lớn", "miếu thờ", "hoàng hôn", "đêm",
                            "two-storey house", "old house", "lotus pond", "big tree", "dusk", "night"],
    "cong_nha_99": ["cổng nhà", "cổng sắt", "trụ gạch", "số nhà 99/7", "hộp thư", "gate", "iron gate", "brick pillars",
                    "house number", "mailbox"],
    "quay_ca_phe_dem": ["quán cà phê", "quầy pha chế", "máy pha cà phê", "bảng menu", "hũ tiền tip", "ban đêm",
                        "cafe", "coffee counter", "espresso machine", "menu board", "barista", "tip jar"],
    "phong_chay_than": ["phòng bệnh", "chạy thận", "máy lọc máu", "giường bệnh", "cột truyền dịch", "đèn ngủ",
                        "dialysis room", "dialysis machine", "hospital bed", "iv pole", "bedside lamp"],
}

TOD_VI = {"dark": "ban đêm, tắt đèn"}
TOD_EN = {"dark": "night, lights off"}
TOD_SCHEMA = {"dark": "night"}
TOD_FLOW = {"dark": "night, almost dark, one lamp glow"}
