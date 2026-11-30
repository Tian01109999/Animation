"""Batch-9 library locations (provenance 'procedural_library'): the condo-tower outbreak story (23rd-floor condo unit,
its door, bedroom, bathroom and corridors, a fire stairwell, a balcony over the river with a cable-stayed bridge, the
penthouse entry and lounge, a wedding banquet hall, a steel elevator, a nursery).

Flat side-view vector drawings in skia (original, no tracing). Baked text is ENGLISH and generic: room numbers
2301-2309, EXIT, ELECTRICAL ROOM, FIRE HOSE, FL. 10, banquet initials "P & B". Seat slots carry pose="sit" so no
auto chair is added there (render/seats.py). Beds/sofas used for lying characters are listed in render/lie_spots.py.

Registered into locgen.LIBRARY_SCENES / LIBRARY_TAGS at the end of locgen (like batches 5, 7 and 8).
"""
from __future__ import annotations

import math
import random

import skia

from .locgen import H, W, Scene, _Bake, _R, _vignette, glow, lin_paint, new_surface, rad_paint
from .locgen_batch8 import _night, _panel_door, _plaster, _slot
from .skutil import fill, oval, poly, rrect, shade, stroke


# =================================================================== shared pieces
def _floor_boards(c, top, col="#6a4a34", bottom=H, n=9) -> None:
    c.drawRect(_R(0, top, W, bottom), lin_paint((0, top), (0, bottom), [col, shade(col, -0.25)]))
    for k in range(n):
        y = top + (bottom - top) * (k / n) ** 1.6
        c.drawLine(0, y, W, y, stroke(shade(col, -0.12), 4, 0.7))
    for k in range(-6, 30):
        x = k * 240
        c.drawLine(x, top, x - 900, bottom, stroke(shade(col, -0.1), 3, 0.35))


def _sconce(c, x, y, lit=True, col="#e8d8b0") -> None:
    c.drawRect(_R(x - 10, y + 20, x + 10, y + 120), fill("#c8a050"))
    c.drawPath(poly([(x - 48, y - 60), (x + 48, y - 60), (x + 30, y + 30), (x - 30, y + 30)]), fill(col))
    if lit:
        glow(c, x, y - 40, 520, "#ffd890", 0.4)


def _chain_lock(c, x, y, s_=1.0) -> None:
    c.drawRect(_R(x - 18 * s_, y - 14 * s_, x + 18 * s_, y + 14 * s_), fill("#c8ccd2"))
    p = skia.Path()
    p.moveTo(x, y)
    p.quadTo(x + 70 * s_, y + 60 * s_, x + 150 * s_, y + 6 * s_)
    pt = stroke("#d8dce0", 6 * s_)
    pt.setPathEffect(skia.DashPathEffect.Make([10 * s_, 8 * s_], 0))
    c.drawPath(p, pt)
    c.drawRect(_R(x + 140 * s_, y - 8 * s_, x + 170 * s_, y + 22 * s_), fill("#3a3a3e"))


def _flat_door(c, l, t, r, b, col="#7a5236", number=None, bk=None, chain=False, peep=True, lever=True) -> None:
    c.drawRect(_R(l - 26, t - 26, r + 26, b), fill(shade(col, -0.35)))
    c.drawRect(_R(l, t, r, b), lin_paint((l, 0), (r, 0), [shade(col, 0.06), col, shade(col, -0.06)]))
    mid = t + (b - t) * 0.44
    c.drawRect(_R(l + 50, t + 60, r - 50, mid - 20), stroke(shade(col, -0.28), 10))
    c.drawRect(_R(l + 50, mid + 20, r - 50, b - 60), stroke(shade(col, -0.28), 10))
    if number and bk is not None:
        c.drawPath(rrect((l + r) / 2 - 95, t + 140, (l + r) / 2 + 95, t + 220, 10), fill("#e8eaee"))
        bk.text(c, number, (l + r) / 2, t + 180, 54, "#2a2c32")
    if peep:
        c.drawCircle((l + r) / 2, t + (300 if number else 240), 13, fill("#d8b060"))
    if lever:
        hy = mid + 60
        c.drawRect(_R(r - 90, hy - 50, r - 70, hy + 60), fill("#c8ccd2"))
        c.drawPath(rrect(r - 210, hy - 18, r - 70, hy + 6, 10), fill("#e0e4e8"))
        c.drawRect(_R(r - 96, mid - 60, r - 66, mid - 20), fill("#2a2a2e"))
    if chain:
        _chain_lock(c, (l + r) / 2 - 20, t + 400)


def _sofa_modern(c, l, r, floor, col="#7c808a", pillow="#c8a070") -> None:
    seat = floor - 300
    c.drawPath(rrect(l + 60, floor - 640, r - 60, seat + 40, 60), fill(shade(col, 0.04)))
    n = 3
    cw = (r - l - 240) / n
    for k in range(n):
        x = l + 120 + k * cw
        c.drawPath(rrect(x + 6, floor - 560, x + cw - 6, seat + 20, 40), fill(shade(col, 0.1)))
    c.drawPath(rrect(l + 100, seat - 30, r - 100, seat + 110, 34), fill(shade(col, 0.16)))
    for x in (l, r - 150):
        c.drawPath(rrect(x, floor - 470, x + 150, floor - 70, 50), fill(shade(col, -0.06)))
    for x in (l + 70, r - 90):
        c.drawRect(_R(x, floor - 80, x + 20, floor), fill("#2a2a2e"))
    if pillow:
        c.save()
        c.rotate(-10, l + (r - l) * 0.38, floor - 470)
        c.drawPath(rrect(l + (r - l) * 0.3, floor - 590, l + (r - l) * 0.46, floor - 380, 40), fill(pillow))
        c.restore()


def _bottles(c, x, base, n=3, h=240, gap=90) -> None:
    for k in range(n):
        bx = x + k * gap
        c.drawPath(rrect(bx - 32, base - h, bx + 32, base, 16), fill("#b8d0e8", 0.9))
        c.drawRect(_R(bx - 32, base - h * 0.45, bx + 32, base - h * 0.3), fill("#f2f4f6"))
        c.drawRect(_R(bx - 16, base - h - 34, bx + 16, base - h + 4), fill("#2a6ac8"))


def _wedding_frame(c, l, t, r, b, wood="#4a3020") -> None:
    c.drawRect(_R(l, t, r, b), fill(wood))
    c.drawRect(_R(l + 22, t + 22, r - 22, b - 22), fill("#e8d8c4"))
    c.drawRect(_R(l + 22, t + (b - t) * 0.62, r - 22, b - 22), fill("#cfbca4"))
    w = r - l
    gx, bx_ = l + w * 0.4, l + w * 0.6
    hy = t + (b - t) * 0.34
    R = (b - t) * 0.11
    c.drawPath(rrect(gx - R * 1.1, hy + R * 0.8, gx + R * 1.1, b - 22, R * 0.5), fill("#2e2a28"))
    c.drawCircle(gx, hy, R, fill("#b07a52"))
    c.drawPath(poly([(bx_ - R * 1.3, b - 22), (bx_ + R * 1.3, b - 22), (bx_ + R * 0.8, hy + R), (bx_ - R * 0.8, hy + R)]),
               fill("#f6f2ea"))
    c.drawCircle(bx_, hy, R, fill("#e0b894"))
    c.drawArc(_R(bx_ - R * 1.1, hy - R * 1.3, bx_ + R * 1.1, hy + R * 0.4), 200, 140, False, stroke("#7a5236", R * 0.3))


def _floor_lamp(c, x, floor, h=900, lit=True, col="#f2e2b8") -> None:
    c.drawRect(_R(x - 8, floor - h, x + 8, floor), fill("#c8a050"))
    c.drawPath(oval(x, floor - 6, 70, 14), fill("#b08a40"))
    c.drawPath(poly([(x - 120, floor - h + 180), (x + 120, floor - h + 180), (x + 80, floor - h), (x - 80, floor - h)]),
               fill(col))
    if lit:
        glow(c, x, floor - h + 120, 760, "#ffd890", 0.42)


def _skyline(c, top, horizon, night=True, seed=3, lit=0.45, col=None) -> None:
    rng = random.Random(seed)
    x = -40
    base = col or ("#141c30" if night else "#7a828e")
    while x < W:
        w = rng.uniform(110, 280)
        h = rng.uniform(0.25, 1.0) * (horizon - top)
        bc = shade(base, rng.uniform(-0.15, 0.15))
        c.drawRect(_R(x, horizon - h, x + w, horizon), fill(bc))
        if rng.random() < 0.3:
            c.drawLine(x + w / 2, horizon - h, x + w / 2, horizon - h - 60, stroke(bc, 5))
            c.drawCircle(x + w / 2, horizon - h - 60, 7, fill("#e84a3a"))
        for wy in range(int(horizon - h + 30), int(horizon - 20), 46):
            for wx in range(int(x + 16), int(x + w - 20), 38):
                if rng.random() < lit:
                    c.drawRect(_R(wx, wy, wx + 14, wy + 20), fill(rng.choice(["#f6d88a", "#ffe8b0", "#c8d8f0"]),
                                                                    0.85 if night else 0.4))
        x += w + rng.uniform(0, 30)


def _river(c, top, bottom, night=True, seed=4) -> None:
    c.drawRect(_R(0, top, W, bottom), lin_paint((0, top), (0, bottom), ["#121a2c", "#0a0e18"] if night else
                                                ["#8a9098", "#6a7078"]))
    rng = random.Random(seed)
    for _ in range(120):
        x, y = rng.uniform(0, W), rng.uniform(top + 10, bottom)
        w = rng.uniform(30, 120)
        c.drawLine(x, y, x + w, y, stroke(rng.choice(["#e8a040", "#f2d080", "#8aa0c8"]) if night else "#c8ccd2", 4,
                                          rng.uniform(0.3, 0.8)))


def _cable_bridge(c, cx, deck, top, span, night=True) -> None:
    col = "#c8ccd8" if night else "#e8eaee"
    c.drawRect(_R(cx - span, deck - 8, cx + span, deck + 14), fill("#3a3e4a" if night else "#6a6e78"))
    c.drawPath(poly([(cx - 26, deck), (cx + 26, deck), (cx + 10, top), (cx - 10, top)]), fill("#4a4e5a" if night else "#7a7e88"))
    for k in range(1, 15):
        for sgn in (-1, 1):
            c.drawLine(cx, top + 40 + k * 6, cx + sgn * span * k / 14, deck, stroke(col, 3, 0.75))
    for k in range(-30, 31):
        c.drawCircle(cx + k * span / 30, deck - 14, 6, fill("#f6d88a"))
    c.drawCircle(cx, top, 9, fill("#e84a3a"))


def _lanterns(c, n=9, seed=7, top=300, bottom=1900) -> None:
    rng = random.Random(seed)
    for _ in range(n):
        x, y = rng.uniform(200, W - 200), rng.uniform(top, bottom)
        r = rng.uniform(22, 46)
        glow(c, x, y, r * 6, "#ff9a40", 0.5)
        c.drawPath(poly([(x - r * 0.8, y - r), (x + r * 0.8, y - r), (x + r * 0.55, y + r * 0.6), (x - r * 0.55, y + r * 0.6)]),
                   fill("#ffc070"))
        c.drawPath(oval(x, y + r * 0.2, r * 0.3, r * 0.4), fill("#fff0c0"))


def _helicopter(c, x, y, s_=1.0, beam=False) -> None:
    if beam:
        c.drawPath(poly([(x - 10 * s_, y + 20 * s_), (x + 10 * s_, y + 20 * s_), (x + 160 * s_, y + 1400 * s_),
                         (x + 40 * s_, y + 1400 * s_)]), fill("#e8eef8", 0.22))
    c.drawPath(oval(x, y, 110 * s_, 46 * s_), fill("#141820"))
    c.drawRect(_R(x + 90 * s_, y - 10 * s_, x + 300 * s_, y + 10 * s_), fill("#141820"))
    c.drawPath(poly([(x + 280 * s_, y - 40 * s_), (x + 310 * s_, y - 40 * s_), (x + 300 * s_, y + 10 * s_)]), fill("#141820"))
    c.drawLine(x - 260 * s_, y - 60 * s_, x + 260 * s_, y - 60 * s_, stroke("#2a2e36", 8 * s_))
    c.drawLine(x, y - 60 * s_, x, y - 40 * s_, stroke("#2a2e36", 8 * s_))
    c.drawPath(oval(x - 40 * s_, y - 6 * s_, 46 * s_, 24 * s_), fill("#3a5a7a"))
    c.drawLine(x - 90 * s_, y + 60 * s_, x + 90 * s_, y + 60 * s_, stroke("#141820", 6 * s_))
    c.drawCircle(x + 300 * s_, y - 30 * s_, 8 * s_, fill("#e84a3a"))


def _bed_double(c, l, r, floor, head_col="#6a5040", sheet="#f6f4f0", duvet=None) -> None:
    c.drawPath(rrect(l - 60, floor - 900, r + 60, floor - 60, 30), fill(head_col))
    seg = (r - l + 120) / 6
    for k in range(1, 6):
        c.drawLine(l - 60 + k * seg, floor - 860, l - 60 + k * seg, floor - 320, stroke(shade(head_col, -0.15), 6))
    c.drawRect(_R(l - 60, floor - 320, r + 60, floor - 60), fill(shade(head_col, -0.12)))
    c.drawPath(rrect(l, floor - 470, r, floor - 230, 40), fill(sheet))
    for k, x in enumerate((l + 40, l + (r - l) * 0.34)):
        c.drawPath(rrect(x, floor - 590, x + (r - l) * 0.3, floor - 430, 70), fill("#ffffff"))
    c.drawPath(rrect(l + (r - l) * 0.36, floor - 520, r + 30, floor - 190, 60), fill(duvet or sheet))
    c.drawArc(_R(l + (r - l) * 0.45, floor - 430, r - 80, floor - 300), 200, 120, False, stroke(shade(duvet or sheet, -0.12), 6))
    c.drawPath(oval((l + r) / 2, floor - 30, (r - l) * 0.6, 40), fill("#000000", 0.25))


def _nightstand(c, x, floor, lamp=True, lit=True) -> None:
    c.drawRect(_R(x - 130, floor - 380, x + 130, floor), fill("#a07a56"))
    c.drawLine(x - 130, floor - 190, x + 130, floor - 190, stroke("#7a5a3a", 6))
    if lamp:
        c.drawRect(_R(x - 6, floor - 640, x + 6, floor - 380), fill("#c8a050"))
        c.drawPath(poly([(x - 100, floor - 620), (x + 100, floor - 620), (x + 70, floor - 780), (x - 70, floor - 780)]),
                   fill("#f6e6b8"))
        if lit:
            glow(c, x, floor - 700, 520, "#ffd890", 0.35)


def _ac_unit(c, l, t, w=520) -> None:
    c.drawPath(rrect(l, t, l + w, t + 170, 26), fill("#eeeeea"))
    c.drawLine(l + 40, t + 130, l + w - 40, t + 130, stroke("#c8c8c2", 5))


def _tiles(c, l, t, r, b, base="#e6e8ea", size=120, line="#c4c8cc") -> None:
    c.drawRect(_R(l, t, r, b), fill(base))
    x = l
    while x <= r:
        c.drawLine(x, t, x, b, stroke(line, 4))
        x += size
    y = t
    while y <= b:
        c.drawLine(l, y, r, y, stroke(line, 4))
        y += size


def _red_tint(c, a=0.42) -> None:
    c.drawRect(_R(0, 0, W, H), fill("#8a1a14", a))
    glow(c, W / 2, 300, 1600, "#ff4a30", 0.25)


# =================================================================== 1. penthouse double-door entry
def scene_cua_penthouse_go(tod: str) -> Scene:
    s = new_surface()
    c = s.getCanvas()
    c.drawRect(_R(0, 0, W, 2000), fill("#6a4a30"))
    for x in range(0, W, 190):
        c.drawLine(x, 0, x, 2000, stroke("#5a3c24", 6))
    c.drawRect(_R(0, 2000, W, H), lin_paint((0, 2000), (0, H), ["#cfc8bc", "#a8a094"]))
    l, r, t, b = 1230, 2610, 600, 2000
    c.drawRect(_R(l - 30, t - 40, r + 30, t - 10), fill("#d8b060"))
    c.drawRect(_R(l, t, r, b), fill("#3a2214"))
    mid = (l + r) / 2
    for dl, dr in ((l + 40, mid - 10), (mid + 10, r - 40)):
        c.drawRect(_R(dl, t + 30, dr, b), fill("#5a3420"))
        ph = (b - t - 200) / 3
        for k in range(3):
            y = t + 80 + k * (ph + 30)
            c.drawPath(rrect(dl + 40, y, dr - 40, y + ph, 12), fill("#6a3e26"))
            c.drawPath(rrect(dl + 40, y, dr - 40, y + ph, 12), stroke("#2a160c", 8))
            p = skia.Path()
            p.moveTo(dl + 80, y + ph * 0.5)
            p.cubicTo(dl + (dr - dl) * 0.35, y + ph * 0.15, dl + (dr - dl) * 0.65, y + ph * 0.85, dr - 80, y + ph * 0.45)
            c.drawPath(p, stroke("#b08a50", 6))
    c.drawPath(rrect(mid - 140, 1500, mid - 20, 1540, 14), fill("#d8b060"))
    c.drawPath(rrect(mid + 20, 1500, mid + 140, 1540, 14), fill("#d8b060"))
    c.drawCircle(mid - 20, 1520, 22, fill("#d8b060"))
    c.drawCircle(mid + 20, 1520, 22, fill("#d8b060"))
    c.drawPath(rrect(mid - 30, 1380, mid + 30, 1420, 6), fill("#c8a040"))
    c.drawCircle(mid + 90, 1180, 22, stroke("#d8b060", 8))
    _chain_lock(c, mid - 70, 1290, 1.0)
    for x in (1080, 2760):
        _sconce(c, x, 650, lit=tod != "dark")
    c.drawRect(_R(3000, 1640, 3500, 1660), fill("#2a1e16"))
    for x in (3020, 3480):
        c.drawRect(_R(x - 6, 1660, x + 6, 2000), fill("#c8a050"))
    c.drawCircle(3260, 1300, 240, stroke("#d8b060", 18))
    c.drawCircle(3260, 1300, 230, fill("#6a5a4a", 0.6))
    c.drawPath(poly([(3070, 1640), (3150, 1640), (3135, 1480), (3085, 1480)]), fill("#d8b060"))
    c.drawCircle(3110, 1450, 38, fill("#d8b060"))
    c.drawCircle(3110, 1390, 26, fill("#d8b060"))
    c.drawPath(rrect(3340, 1560, 3400, 1640, 8), fill("#d8dce0"))
    c.drawLine(3370, 1560, 3390, 1280, stroke("#4a7a3a", 6))
    for k in range(5):
        c.drawCircle(3380 + k * 6, 1300 + k * 40, 14, fill("#c88ac8" if k % 2 else "#e8d0f0"))
    c.drawPath(rrect(560, 1500, 680, 2000, 10), fill("#2a2a30"))
    for dx in (-20, 20):
        c.drawLine(620 + dx, 1500, 620 + dx * 2, 1180, stroke("#1a1a1e", 10))
    if tod == "dark":
        _night(c, 0.72)
        glow(c, mid, 900, 900, "#c8d0e8", 0.18)
    else:
        _night(c, 0.2, "#2a1a0c")
    _vignette(c, 0.5)
    slots = {"door": _slot(mid - 300, 2010, 1.0), "left": _slot(800, 2030, 1.0), "center": _slot(mid, 2030, 1.0),
             "right": _slot(3000, 2030, 1.0), "far_right": _slot(3500, 2050, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=2030)


# =================================================================== 2. penthouse lounge with glass wall
def scene_phong_khach_penthouse_dem(tod: str) -> Scene:
    s = new_surface()
    c = s.getCanvas()
    c.drawRect(_R(0, 0, W, 1500), lin_paint((0, 0), (0, 1500), ["#0e1424", "#1c2238", "#3a2a3a"]))
    rng = random.Random(9)
    for _ in range(80):
        c.drawCircle(rng.uniform(0, W), rng.uniform(0, 700), rng.uniform(1.5, 4), fill("#ffffff", rng.uniform(0.3, 0.8)))
    _skyline(c, 450, 1100, night=True, seed=5, lit=0.3)
    _river(c, 1100, 1500, night=True)
    _lanterns(c, 10, seed=3, top=600, bottom=1300)
    _helicopter(c, 2600, 160, 0.6, beam=True)
    for x in (560, 1280, 2000, 2720, 3440):
        c.drawRect(_R(x - 18, 0, x + 18, 1500), fill("#1a140e"))
    c.drawRect(_R(0, 0, 220, 1500), fill("#2a1e14"))
    c.drawRect(_R(3660, 0, W, 1500), fill("#2a1e14"))
    c.drawRect(_R(0, 1500, W, H), lin_paint((0, 1500), (0, H), ["#cfcac2", "#9a958e"]))
    c.drawPath(oval(1960, 1980, 1500, 140), fill("#4a1a1e"))
    c.drawPath(oval(1960, 1980, 1460, 124), stroke("#8a5a30", 6))
    c.drawRect(_R(0, 160, 300, 1500), fill("#3a2616"))
    for k, y in enumerate((420, 700, 980)):
        c.drawRect(_R(0, y, 300, y + 20), fill("#6a4a2a"))
        for j in range(3):
            c.drawPath(rrect(30 + j * 80, y - 170, 70 + j * 80, y, 12), fill(["#2a6a3a", "#a03a2a", "#d8a040"][(j + k) % 3]))
    c.drawPath(rrect(0, 1300, 780, 1360, 10), fill("#ece8e0"))
    c.drawRect(_R(0, 1360, 760, 1820), fill("#4a2e1c"))
    for x in (40, 290, 540):
        c.drawPath(rrect(x, 1400, x + 220, 1780, 12), stroke("#2a1a0e", 8))
    c.drawPath(oval(330, 1560, 120, 26), fill("#6a4a2a"))
    for x in (250, 410):
        c.drawLine(330, 1580, x, 1960, stroke("#b08a50", 10))
    c.drawLine(380, 600, 380, 820, stroke("#2a2a2a", 4))
    c.drawPath(poly([(300, 900), (460, 900), (420, 820), (340, 820)]), fill("#e8c070"))
    glow(c, 380, 900, 400, "#ffd890", 0.35)
    sl, sr, fl = 1100, 2900, 1900
    c.drawPath(rrect(sl, 1340, sr, 1640, 80), fill("#efe8dc"))
    c.drawPath(rrect(sl - 120, 1440, sl + 120, 1840, 70), fill("#e8e0d2"))
    c.drawPath(rrect(sr - 120, 1440, sr + 120, 1840, 70), fill("#e8e0d2"))
    c.drawPath(rrect(sl + 60, 1600, sr - 60, 1840, 50), fill("#f4eee4"))
    c.drawPath(rrect(sl + 160, 1400, sl + 420, 1600, 40), fill("#6a1a24"))
    c.drawPath(rrect(sr - 420, 1400, sr - 160, 1600, 40), fill("#d8a838"))
    c.drawPath(rrect(1250, 1860, 2650, 1890, 8), fill("#c8dce8", 0.5))
    for x in (1280, 2620):
        c.drawRect(_R(x - 6, 1890, x + 6, 2040), fill("#c8a050"))
    c.drawPath(rrect(1740, 1700, 1800, 1860, 14), fill("#c8803a"))
    c.drawRect(_R(1758, 1650, 1782, 1700), fill("#e8e8e8"))
    _floor_lamp(c, 1060, 1960, 1000)
    _floor_lamp(c, 3000, 1960, 1000)
    c.drawPath(poly([(3420, 1980), (3600, 1980), (3640, 1500), (3560, 1260), (3460, 1260), (3380, 1500)]), fill("#f6f6f4"))
    p = skia.Path()
    p.moveTo(3470, 1400)
    p.cubicTo(3560, 1360, 3600, 1520, 3510, 1600)
    c.drawPath(p, stroke("#2a5aa8", 16))
    c.drawCircle(3530, 1700, 36, stroke("#2a5aa8", 12))
    _vignette(c, 0.45)
    slots = {"sofa": _slot(2000, 1900, 1.0, pose="sit"), "left": _slot(900, 2060, 1.05), "center": _slot(2000, 2060, 1.05),
             "right": _slot(3100, 2060, 1.05), "bar": _slot(480, 2060, 1.05)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=2060)


# =================================================================== 3. condo unit 2307 (door, kitchenette, sofa)
def scene_can_ho_2307(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1720, "#ddd2c0", seed=21)
    c.drawRect(_R(0, 0, W, 90), fill("#cfc4b0"))
    for x in (600, 1960, 3300):
        c.drawPath(oval(x, 96, 60, 12), fill("#fff4d8"))
    c.drawRect(_R(0, 1700, W, H), lin_paint((0, 1700), (0, H), ["#6e4e36", "#4a3222"]))
    for k in range(-4, 24):
        c.drawLine(k * 220, 1700, k * 220 - 600, H, stroke("#5a3e2a", 3, 0.5))
    _flat_door(c, 300, 560, 700, 1700, number="2307", bk=bk)
    c.drawRect(_R(800, 470, 1760, 960), fill("#f2eee6"))
    for x in (800, 1120, 1440):
        c.drawRect(_R(x + 14, 484, x + 306, 946), stroke("#d0c8bc", 6))
    c.drawRect(_R(780, 1150, 1780, 1190), fill("#2a2a2e"))
    c.drawRect(_R(800, 1190, 1760, 1700), fill("#f2eee6"))
    for x in (800, 1120, 1440):
        c.drawRect(_R(x + 14, 1210, x + 306, 1680), stroke("#d0c8bc", 6))
    _bottles(c, 950, 1150)
    c.drawPath(rrect(1450, 1010, 1620, 1150, 14), fill("#3a3a3e"))
    c.drawArc(_R(1490, 950, 1580, 1060), 180, 180, False, stroke("#3a3a3e", 10))
    c.drawRect(_R(1880, 720, 2280, 1700), fill("#2e2a28"))
    c.drawRect(_R(1860, 700, 2300, 730), fill("#9a8e80"))
    c.drawLine(1930, 1700, 2000, 1420, stroke("#4a4440", 5))
    c.drawLine(2000, 1420, 2250, 1420, stroke("#4a4440", 5))
    _wedding_frame(c, 2600, 700, 3200, 1080)
    _sofa_modern(c, 2400, 3420, 1720)
    _floor_lamp(c, 3540, 1720, 900, lit=tod != "dark")
    c.save()
    c.clipRect(_R(3640, 560, W, 1720))
    c.drawRect(_R(3640, 560, W, 1720), fill("#141a28"))
    _skyline(c, 760, 1500, night=True, seed=11, lit=0.4)
    c.drawRect(_R(3640, 1500, W, 1720), fill("#0e121c"))
    c.restore()
    c.drawRect(_R(3620, 540, 3660, 1720), fill("#3a3a3e"))
    if tod == "dark":
        _night(c, 0.68, "#0c1020")
        glow(c, 3540, 900, 800, "#ffd890", 0.12)
    _vignette(c, 0.4)
    slots = {"sofa": _slot(2900, 1720, 1.0, pose="sit"), "door": _slot(520, 1900, 1.0), "counter": _slot(1280, 1900, 1.0),
             "left": _slot(900, 1900, 1.0), "center": _slot(1900, 1900, 1.0), "right": _slot(3000, 1900, 1.0),
             "far_right": _slot(3480, 1900, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1900)


# =================================================================== 4. condo door barricaded with the sofa
def scene_cua_can_ho_sofa_chan(tod: str) -> Scene:
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1720, "#dccdb4", seed=31)
    c.drawRect(_R(0, 0, W, 90), fill("#cfc2a8"))
    c.drawRect(_R(0, 1700, W, H), lin_paint((0, 1700), (0, H), ["#6e4e36", "#4a3222"]))
    c.drawRect(_R(0, 1680, W, 1720), fill("#8a8276"))
    _flat_door(c, 1160, 600, 1640, 1720, chain=True)
    c.drawRect(_R(900, 880, 1060, 890), fill("#3a3a3a"))
    for x in (930, 1030):
        c.drawCircle(x, 920, 8, fill("#c8a050"))
    c.drawPath(rrect(1720, 1030, 1780, 1110, 6), fill("#f2f0ea"))
    c.drawRect(_R(580, 1180, 960, 1720), fill("#7a5236"))
    c.drawLine(580, 1450, 960, 1450, stroke("#5a3a22", 6))
    for y in (1200, 1470):
        c.drawRect(_R(600, y, 940, y + 230), stroke("#5a3a22", 6))
    c.drawPath(rrect(720, 1100, 820, 1180, 10), fill("#a8603a"))
    c.drawCircle(770, 1080, 60, fill("#2e6a3a"))
    _sofa_modern(c, 1300, 2700, 1720, col="#7a7e88", pillow=None)
    if tod == "dark":
        _night(c, 0.72, "#0c1020")
        glow(c, 1400, 1000, 1200, "#a8b8d8", 0.18)
    _vignette(c, 0.45)
    slots = {"left": _slot(500, 1950, 1.05), "center": _slot(1950, 1950, 1.05), "right": _slot(3000, 1950, 1.05),
             "sofa": _slot(2000, 1720, 1.0, pose="sit")}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1950)


# =================================================================== 5. bedroom with the wedding photo
def scene_phong_ngu_anh_cuoi(tod: str) -> Scene:
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1760, "#e2d4bc", seed=41)
    c.drawRect(_R(0, 0, W, 110), fill("#d2c4aa"))
    for x in (500, 1920, 3340):
        c.drawPath(oval(x, 116, 60, 12), fill("#fff4d8"))
    c.drawRect(_R(0, 1740, W, H), lin_paint((0, 1740), (0, H), ["#6e4e36", "#4a3222"]))
    for k in range(-4, 24):
        c.drawLine(k * 220, 1740, k * 220 - 600, H, stroke("#5a3e2a", 3, 0.5))
    lit = tod != "dark"
    _bed_double(c, 1360, 2620, 1760)
    _nightstand(c, 1060, 1760, lit=lit)
    _nightstand(c, 2920, 1760, lit=lit)
    _wedding_frame(c, 1640, 420, 2280, 820)
    _ac_unit(c, 2700, 260)
    c.drawPath(poly([(600, 1760), (900, 1760), (870, 1560), (760, 1500), (640, 1560)]), fill("#7a1e2a"))
    c.drawArc(_R(660, 1480, 860, 1640), 200, 140, False, stroke("#d8b040", 8))
    c.drawPath(rrect(3560, 180, 3800, 1760, 10), fill("#8a7a68"))
    for k in range(6):
        c.drawLine(3580 + k * 40, 180, 3580 + k * 40, 1760, stroke("#6a5a4a", 5))
    if tod == "dark":
        _night(c, 0.7, "#0c1020")
        glow(c, 2920, 1060, 700, "#ffd890", 0.14)
    _vignette(c, 0.4)
    slots = {"bed": _slot(1990, 1530, 0.95, pose="sit"), "left": _slot(700, 1960, 1.0), "center": _slot(1990, 1960, 1.0),
             "right": _slot(3300, 1960, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1960)


# =================================================================== 6. 23rd-floor corridor in perspective
def scene_hanh_lang_tang_23(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    cx, cy = W / 2, 820
    vl, vt, vr, vb = cx - 70, cy - 120, cx + 70, cy + 120
    c.drawRect(_R(0, 0, W, H), fill("#d8d2c6"))
    c.drawPath(poly([(0, 0), (W, 0), (vr, vt), (vl, vt)]), fill("#ecebe6"))
    c.drawPath(poly([(0, 0), (vl, vt), (vl, vb), (0, H)]), fill("#cfc6b6"))
    c.drawPath(poly([(W, 0), (vr, vt), (vr, vb), (W, H)]), fill("#c6bcaa"))
    c.drawPath(poly([(0, H), (vl, vb), (vr, vb), (W, H)]), fill("#5a2a26"))
    for sgn in (-1, 1):
        c.drawLine(cx + sgn * 700, H, cx + sgn * 10, vb, stroke("#6e3a32", 5))
    c.drawRect(_R(vl, vt, vr, vb), fill("#8a8e96"))
    for k in range(7):
        u = (k + 1) / 8.5
        y0 = vt * u
        hw = (W / 2) * (1 - u) + 70 * u
        y = 0 + (vt - 0) * u ** 0.6
        w = 240 * (1 - u) + 20
        c.drawPath(poly([(cx - w, y), (cx + w, y), (cx + w * 0.85, y + w * 0.3), (cx - w * 0.85, y + w * 0.3)]), fill("#f6f6f2"))
    rng = random.Random(3)
    nums = ["2301", "2303", "2305", "2307", "2309", "2311"]
    nums_r = ["2302", "2304", "2306", "2308", "2310", "2312"]
    for k in range(6):
        u0 = 0.06 + k * 0.155
        u1 = u0 + 0.07
        for sgn, labels in ((-1, nums), (1, nums_r)):
            def px(u):
                return cx + sgn * ((W / 2) * (1 - u) ** 1.6 + 70)
            x0, x1 = px(u0), px(u1)
            def ytop(u):
                return vt + (0 - vt) * (1 - u) ** 1.6 * 0.75 + 200 * (1 - u) ** 1.6
            def ybot(u):
                return vb + (H - vb) * (1 - u) ** 1.6 * 0.86
            t0, t1, b0, b1 = ytop(u0) + 220 * (1 - u0) ** 1.6, ytop(u1) + 220 * (1 - u1) ** 1.6, ybot(u0), ybot(u1)
            c.drawPath(poly([(x0, t0), (x1, t1), (x1, b1), (x0, b0)]), fill("#7a5236"))
            hh = (b0 - t0) * 0.08
            mx, my = (x0 * 0.5 + x1 * 0.5), (t0 + t1) / 2 + (b0 - t0) * 0.12
            if k < 4:
                size = max(16, 70 * (1 - u0) ** 1.6)
                c.drawRect(_R(mx - size * 1.1, my - size * 0.6, mx + size * 1.1, my + size * 0.6), fill("#e8eaee"))
                bk.text(c, labels[k], mx, my, size, "#2a2c32")
            kx = x1 - (x1 - x0) * 0.15
            c.drawCircle(kx, (t1 + b1) / 2, max(4, 16 * (1 - u0) ** 1.6), fill("#e8eaee"))
            lx = x0 + (x1 - x0) * 1.35
            ly = t0 - (b0 - t0) * 0.02
            glow(c, lx, ly + (b0 - t0) * 0.15, max(60, 260 * (1 - u0) ** 1.6), "#ffd890", 0.35)
            c.drawPath(oval(lx, ly + (b0 - t0) * 0.15, max(6, 30 * (1 - u0) ** 1.6), max(9, 44 * (1 - u0) ** 1.6)),
                       fill("#fbe8c0"))
    c.drawRect(_R(cx - 60, vt - 120, cx + 60, vt - 76), fill("#c8352e"))
    bk.text(c, "EXIT", cx, vt - 98, 28, "#ffffff")
    if tod == "red":
        _red_tint(c, 0.5)
    _vignette(c, 0.45)
    slots = {"center": _slot(cx, 1950, 1.0), "left": _slot(cx - 500, 2080, 1.1), "right": _slot(cx + 500, 2080, 1.1),
             "far": _slot(cx, 1300, 0.45)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1950)


# =================================================================== 7. corridor side view: doors 2305 / 2307 / 2309
def scene_hanh_lang_cua_2307(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1800, "#d6d0c6", seed=51)
    c.drawRect(_R(0, 1740, W, 1800), fill("#8a847a"))
    c.drawRect(_R(0, 1800, W, H), lin_paint((0, 1800), (0, H), ["#3e2224", "#2a1416"]))
    for x, n in ((-120, "2305"), (1650, "2307"), (3420, "2309")):
        _flat_door(c, x, 620, x + 540, 1800, number=n, bk=bk)
    for x in (990, 2860):
        c.drawPath(rrect(x - 28, 650, x + 28, 790, 8), fill("#f2e6c8"))
        if tod != "dark":
            glow(c, x, 720, 560, "#ffe8b0", 0.35)
    if tod == "dark":
        _night(c, 0.68, "#0c1020")
    _vignette(c, 0.4)
    slots = {"door": _slot(1920, 1990, 1.0), "left": _slot(800, 1990, 1.0), "center": _slot(1920, 1990, 1.0),
             "right": _slot(3000, 1990, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1990)


# =================================================================== 8. balcony over the river + cable bridge
def scene_ban_cong_song_cau_day(tod: str) -> Scene:
    s = new_surface()
    c = s.getCanvas()
    night = tod in ("night", "lanterns")
    if night:
        c.drawRect(_R(0, 0, W, 1100), lin_paint((0, 0), (0, 1100), ["#060a16", "#121a30", "#1e2238"]))
        rng = random.Random(13)
        for _ in range(140):
            c.drawCircle(rng.uniform(0, W), rng.uniform(0, 800), rng.uniform(1.5, 4), fill("#ffffff", rng.uniform(0.3, 0.9)))
    else:
        c.drawRect(_R(0, 0, W, 1100), lin_paint((0, 0), (0, 1100), ["#8a9098", "#a8aab0", "#c0b8b0"]))
        glow(c, 3000, 900, 700, "#ffb080", 0.4)
    for k, x in enumerate((700, 1500, 2300)):
        p = fill("#5a2a2a" if night else "#6a6a70", 0.45)
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 60))
        c.drawPath(poly([(x - 80, 1100), (x + 80, 1100), (x + 260, 0), (x + 60, 0)]), p)
    _skyline(c, 300, 1100, night=night, seed=17, lit=0.5 if night else 0.1)
    _cable_bridge(c, 2100, 1020, 620, 1500, night=night)
    _river(c, 1100, 1600, night=night)
    if tod == "lanterns":
        _lanterns(c, 12, seed=5, top=500, bottom=1500)
    if tod == "dawn":
        _helicopter(c, 2300, 460, 0.9)
    else:
        _helicopter(c, 2900, 260, 0.6, beam=True)
    c.drawRect(_R(0, 1560, W, 1590), fill("#9aa0aa"))
    for x in range(260, W, 800):
        c.drawRect(_R(x, 1590, x + 20, 1960), fill("#9aa0aa"))
    c.drawRect(_R(0, 1600, W, 1960), fill("#c8d0dc", 0.12))
    c.drawRect(_R(0, 1960, W, H), lin_paint((0, 1960), (0, H), ["#3a3a40", "#26262a"]))
    for k in range(-4, 24):
        c.drawLine(k * 260, 1960, k * 260 - 300, H, stroke("#2a2a2e", 4))
    c.drawRect(_R(0, 0, 120, 1960), fill("#3a3430"))
    c.drawRect(_R(1000, 1800, 1600, 1840), fill("#7a5236"))
    for x in (1040, 1560):
        c.drawRect(_R(x - 14, 1840, x + 14, 1990), fill("#5a3a22"))
    if night:
        _night(c, 0.15)
    _vignette(c, 0.4)
    slots = {"bench": _slot(1150, 1990, 1.0, pose="sit"), "left": _slot(700, 2000, 1.0), "center": _slot(1920, 2000, 1.0),
             "right": _slot(2900, 2000, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=2000)


# =================================================================== 9. fire stairwell, floor 10
def scene_cau_thang_thoat_hiem_10(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 2000, "#a8a6a2", seed=61, n=90)
    for y in range(300, 2000, 380):
        for x in range(240, W, 400):
            c.drawCircle(x, y, 7, fill("#6a6866"))
    c.drawRect(_R(0, 1960, W, H), fill("#3a3836"))
    c.drawRect(_R(0, 1340, 2600, 1360), fill("#c8c6c2"))
    c.drawRect(_R(820, 720, 1640, 1990), fill("#6a6a6e"))
    c.drawRect(_R(860, 760, 1600, 1990), fill("#8a8c90"))
    c.drawRect(_R(1160, 940, 1300, 1160), fill("#2a2c30"))
    for k in range(5):
        c.drawLine(1160 + k * 35, 940, 1160 + k * 35, 1160, stroke("#6a6c70", 3))
        c.drawLine(1160, 940 + k * 55, 1300, 940 + k * 55, stroke("#6a6c70", 3))
    c.drawRect(_R(950, 1500, 1500, 1540), fill("#c8c8cc"))
    c.drawLine(920, 820, 1100, 800, stroke("#3a3a3a", 10))
    c.drawPath(rrect(950, 600, 1500, 700, 10), fill("#ece8e2"))
    bk.text(c, "ELECTRICAL ROOM", 1225, 650, 46, "#2a2a2a")
    c.drawPath(rrect(1060, 430, 1400, 540, 8), fill("#1e8a4a"))
    bk.text(c, "EXIT", 1270, 485, 54, "#ffffff")
    c.drawRect(_R(1080, 450, 1150, 520), fill("#ffffff"))
    c.drawCircle(1810, 880, 56, fill("#d8352e"))
    c.drawRect(_R(1790, 940, 1830, 970), fill("#c8c8c8"))
    c.drawRect(_R(0, 1000, 480, 1580), fill("#7a1e1a"))
    c.drawRect(_R(20, 1020, 460, 1560), fill("#8a2420"))
    for r_ in (180, 130, 80):
        c.drawCircle(220, 1250, r_, stroke("#c8c2b8", 18))
    bk.text(c, "FIRE HOSE", 240, 1500, 40, "#ffffff")
    c.drawPath(rrect(530, 1700, 640, 2000, 30), fill("#c8352e"))
    c.drawRect(_R(550, 1760, 620, 1830), fill("#ececec"))
    c.drawArc(_R(560, 1610, 720, 1740), 180, 180, False, stroke("#2a2a2a", 10))
    c.drawRect(_R(1820, 700, 2680, 1450), fill("#e8e4de", 0.25))
    bk.text(c, "10", 2250, 1000, 540, "#c8352e", a=0.85)
    bk.text(c, "FL. 10", 2250, 1360, 90, "#7a2a26")
    sx0, sy0 = 2600, 1960
    for k in range(14):
        x = sx0 + k * 92
        y = sy0 - k * 70
        c.drawRect(_R(x, y - 70, x + 92, y), fill("#7a7874"))
        c.drawRect(_R(x, y - 74, x + 92, y - 66), fill("#e8b030"))
    c.drawPath(poly([(sx0, sy0), (W, sy0 - (W - sx0) / 92 * 70), (W, H), (sx0, H)]), fill("#5a5856"))
    c.drawLine(sx0, sy0 - 520, W, sy0 - 520 - (W - sx0) / 92 * 70, stroke("#2a2a2a", 14))
    for k in range(0, 15, 1):
        x = sx0 + k * 92
        c.drawLine(x, sy0 - k * 70 - 70, x, sy0 - 520 - k * 70, stroke("#2a2a2a", 6))
    c.drawLine(3300, 400, 3360, 520, stroke("#5a5856", 4))
    c.drawLine(3360, 520, 3320, 600, stroke("#5a5856", 4))
    if tod == "red":
        _red_tint(c, 0.38)
    else:
        _night(c, 0.66, "#0a0c12")
        glow(c, 1270, 485, 400, "#3aff8a", 0.15)
    _vignette(c, 0.5)
    slots = {"left": _slot(700, 2080, 1.05), "center": _slot(1700, 2080, 1.05), "right": _slot(2300, 2080, 1.05),
             "door": _slot(1230, 2080, 1.05)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=2080)


# =================================================================== 10. tiled bathroom
def scene_phong_tam_gach_trang(tod: str) -> Scene:
    s = new_surface()
    c = s.getCanvas()
    _tiles(c, 0, 0, W, 1900, "#e4e6e8", 160, "#c8ccd0")
    c.drawRect(_R(0, 1900, W, H), fill("#7a7e84"))
    for x in range(0, W, 240):
        c.drawLine(x, 1900, x - 200, H, stroke("#6a6e74", 4))
    c.drawPath(rrect(300, 360, 520, 560, 10), fill("#3a3e46"))
    for k in range(6):
        c.drawLine(330, 390 + k * 28, 490, 390 + k * 28, stroke("#c8ccd2", 5))
    c.drawLine(410, 560, 410, 1000, stroke("#5a5e66", 6))
    c.drawPath(rrect(460, 940, 1000, 1280, 10), fill("#1e3448"))
    c.drawRect(_R(480, 1220, 980, 1260), fill("#e8ecef"))
    c.drawRect(_R(1300, 1080, 1720, 1110), fill("#d8dce0"))
    for k, col in enumerate(("#2a5ab0", "#e8e8e8", "#c03a3a")):
        c.drawPath(rrect(1340 + k * 120, 960 + k * 10, 1400 + k * 120, 1080, 14), fill(col))
    c.drawRect(_R(1700, 680, 2300, 1500), fill("#9aa0a8"))
    c.drawRect(_R(1720, 700, 2280, 1480), fill("#141c2a"))
    c.drawPath(poly([(1800, 1300), (1900, 760), (1960, 760), (1860, 1300)]), fill("#ffffff", 0.08))
    c.drawPath(rrect(1640, 1620, 2360, 1780, 60), fill("#f6f6f6"))
    c.drawRect(_R(1980, 1540, 2010, 1620), fill("#c8ccd2"))
    c.drawLine(1995, 1550, 2080, 1550, stroke("#c8ccd2", 18))
    c.drawPath(poly([(1900, 1780), (2100, 1780), (2060, 1900), (1940, 1900)]), fill("#e8e8e8"))
    p = skia.Path()
    p.moveTo(2600, 320)
    for k in range(10):
        p.lineTo(2600 + (30 if k % 2 else -20), 320 + k * 70)
    c.drawPath(p, stroke("#5a5e66", 5))
    c.drawPath(rrect(2900, 1400, 3260, 1600, 40), fill("#f6f6f6"))
    c.drawPath(rrect(2940, 1560, 3220, 1900, 60), fill("#eeeeee"))
    c.drawPath(rrect(2800, 1200, 3300, 1420, 30), fill("#f2f2f2"))
    c.drawRect(_R(3300, 300, 3700, 640), fill("#8a5a30"))
    c.drawRect(_R(3320, 320, 3680, 620), fill("#c8803a"))
    c.drawLine(3500, 320, 3500, 620, stroke("#8a5a30", 10))
    glow(c, 3500, 470, 500, "#ff9a40", 0.35)
    if tod == "dark":
        _night(c, 0.66, "#0a0c14")
        glow(c, 1900, 1100, 1300, "#e8eef8", 0.2)
    _vignette(c, 0.5)
    slots = {"left": _slot(800, 2080, 1.0), "center": _slot(1950, 2080, 1.0), "right": _slot(2800, 2080, 1.0),
             "floor_sink": _slot(1600, 2080, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=2080)


# =================================================================== 11. wedding banquet hall
def _chandelier(c, x, y, s_=1.0) -> None:
    c.drawLine(x, 0, x, y - 60 * s_, stroke("#c8a050", 4))
    for k, r in enumerate((180, 140, 100)):
        c.drawPath(oval(x, y + k * 50 * s_, r * s_, 26 * s_), stroke("#d8b870", 5))
        for j in range(10):
            a = math.radians(j * 36)
            c.drawLine(x + math.cos(a) * r * s_, y + k * 50 * s_, x + math.cos(a) * r * s_, y + k * 50 * s_ + 40 * s_,
                       stroke("#f2e6c8", 3, 0.8))
    c.drawPath(poly([(x - 20 * s_, y + 160 * s_), (x + 20 * s_, y + 160 * s_), (x, y + 220 * s_)]), fill("#f2f2f2"))
    glow(c, x, y + 60, 360 * s_, "#fff0c8", 0.3)


def _round_table(c, cx, top, w=520, h=300) -> None:
    c.drawPath(rrect(cx - w / 2, top, cx + w / 2, top + h, 60), fill("#f2f0ec"))
    c.drawPath(oval(cx, top + 10, w / 2, 44), fill("#ffffff"))
    for k in range(5):
        x = cx - w / 2 + 40 + k * (w - 80) / 4
        c.drawLine(x, top + 50, x + 10, top + h - 10, stroke("#d8d4cc", 4))
    c.drawLine(cx, top - 300, cx, top, stroke("#c8a050", 6))
    for dx, dy in ((-30, -320), (20, -340), (0, -290)):
        c.drawCircle(cx + dx, top + dy, 46, fill("#f6e8ec"))
    for dx in (-160, 160):
        c.drawRect(_R(cx + dx - 8, top - 90, cx + dx + 8, top), fill("#f6efe0"))
        c.drawPath(oval(cx + dx, top - 102, 8, 14), fill("#ffcf60"))


def _wedding_cake(c, cx, base, tiers=6) -> None:
    c.drawRect(_R(cx - 260, base - 300, cx + 260, base), fill("#f2f0ec"))
    y = base - 300
    for k in range(tiers):
        w = 200 - k * 22
        h = 90
        c.drawPath(rrect(cx - w, y - h, cx + w, y, 10), fill("#faf6ef"))
        c.drawLine(cx - w, y - h * 0.5, cx + w, y - h * 0.5, stroke("#e0c8a0", 4))
        for j in range(3):
            c.drawCircle(cx - w * 0.6 + j * w * 0.6, y - h * 0.65, 9, fill("#e8a0b0"))
        y -= h
    c.drawPath(poly([(cx - 16, y), (cx + 16, y), (cx, y - 60)]), fill("#d8b040"))


def scene_sanh_tiec_cuoi(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    c.drawRect(_R(0, 0, W, 1300), fill("#8a7058"))
    for x in range(0, W, 300):
        c.drawRect(_R(x + 20, 120, x + 280, 1220), stroke("#b8955a", 4))
    rng = random.Random(23)
    for x in range(-100, W, 560):
        p = fill(rng.choice(["#b88a9a", "#a87a8a", "#c8a0a8"]), 0.35)
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 30))
        c.drawPath(oval(x + 200, 650, 200, 650), p)
    c.drawRect(_R(0, 1200, W, 1290), fill("#3e2a1e"))
    c.drawRect(_R(0, 1290, W, H), lin_paint((0, 1290), (0, H), ["#7a5638", "#4a3222"]))
    for k in range(-4, 30):
        c.drawLine(k * 170, 1290, k * 170 - 500, H, stroke("#6a4a30", 3, 0.6))
    c.drawPath(oval(1920, 1800, 1500, 200), fill("#000000", 0.15))
    c.drawRect(_R(1100, 1160, 2740, 1290), fill("#2a1c14"))
    c.drawPath(poly([(980, 1290), (1100, 1290), (1160, 400), (980, 400)]), fill("#f2ead8"))
    c.drawPath(poly([(2860, 1290), (2740, 1290), (2680, 400), (2860, 400)]), fill("#f2ead8"))
    c.drawRect(_R(1220, 580, 2620, 1180), fill("#fbf6ec"))
    for k in range(70):
        a = math.pi * k / 69
        x = 1920 - math.cos(a) * 560
        y = 1160 - math.sin(a) * 520
        c.drawCircle(x + rng.uniform(-14, 14), y + rng.uniform(-14, 14), rng.uniform(24, 46),
                     fill(rng.choice(["#fff4e0", "#f6e0e8", "#e4f0e0", "#f8ecd0"]), 0.9))
    for k in range(40):
        c.drawCircle(1300 + k * 33 + rng.uniform(-10, 10), 1170 + rng.uniform(-10, 10), rng.uniform(16, 30),
                     fill(rng.choice(["#fff4e0", "#f6e0e8", "#e4f0e0"]), 0.95))
    bk.text(c, "P & B", 1920, 800, 120, "#c8a880", a=0.6)
    for x in (800, 1920, 3040):
        _chandelier(c, x, 140, 0.8)
    for cx, top in ((260, 1620), (880, 1680), (3420, 1640)):
        _round_table(c, cx, top)
    _wedding_cake(c, 2800, 1900)
    if tod == "red":
        _red_tint(c, 0.4)
    else:
        glow(c, 1920, 900, 1400, "#fff0c8", 0.2)
    _vignette(c, 0.4)
    slots = {"stage": _slot(1920, 1600, 0.85), "left": _slot(1500, 1900, 0.9), "center": _slot(1920, 1900, 0.9),
             "right": _slot(2400, 1900, 0.9), "far_left": _slot(560, 2050, 1.0), "far_right": _slot(3350, 2050, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=1900)


# =================================================================== 12. steel elevator interior
def scene_thang_may_inox(tod: str) -> Scene:
    bk = _Bake()
    s = new_surface()
    c = s.getCanvas()
    c.drawRect(_R(0, 0, W, H), lin_paint((0, 0), (W, 0), ["#7a828e", "#b8c0cc", "#8a929e", "#b0b8c4", "#7a828e"]))
    c.drawRect(_R(0, 0, W, 90), fill("#c8ccd4"))
    c.drawRect(_R(0, 2000, W, H), fill("#2a2c30"))
    c.drawRect(_R(1150, 380, 2690, 2000), fill("#9aa2ae"))
    c.drawRect(_R(1300, 520, 2540, 1580), fill("#b6bec8"))
    c.drawPath(poly([(1500, 520), (1700, 520), (1500, 1300)]), fill("#ffffff", 0.08))
    c.drawRect(_R(0, 1080, 1150, 1110), fill("#d8dce2"))
    c.drawRect(_R(2690, 1080, W, 1110), fill("#d8dce2"))
    c.drawPath(rrect(3000, 1100, 3260, 1700, 18), fill("#2a2c32"))
    c.drawRect(_R(3030, 1130, 3230, 1250), fill("#141416"))
    bk.text(c, "23", 3130, 1190, 90, "#e8402e")
    for row in range(6):
        for col in range(2):
            on = row == 0 and col == 0
            c.drawCircle(3080 + col * 100, 1310 + row * 66, 24, fill("#e8b030" if on else "#c8ccd2"))
    glow(c, 1920, 0, 1400, "#ffffff", 0.25)
    _vignette(c, 0.4)
    slots = {"center": _slot(1920, 2140, 1.25), "left": _slot(1200, 2140, 1.25), "right": _slot(2640, 2140, 1.25)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, baked_signs=bk.items, floor_y=2140)


# =================================================================== 13. nursery with crib and rocking chair
def scene_phong_em_be_noi(tod: str) -> Scene:
    s = new_surface()
    c = s.getCanvas()
    _plaster(c, 0, 0, W, 1620, "#e2d6c2", seed=71)
    c.drawRect(_R(0, 1600, W, 1640), fill("#9a948a"))
    _floor_boards(c, 1640, "#7a5a40")
    for x, y, col in ((780, 220, "#3a8ad8"), (1060, 280, "#e8c040"), (1340, 330, "#e87aa0")):
        c.drawRect(_R(x - 70, y - 14, x + 70, y + 14), fill(col))
        c.drawRect(_R(x - 14, y - 70, x + 14, y + 70), fill(col))
    wood = "#c08a58"
    l, r, t, b = 460, 1760, 580, 1600
    for x in (l, r - 70):
        c.drawPath(rrect(x, t, x + 70, b, 10), fill(wood))
    c.drawRect(_R(l + 70, t + 100, r - 70, t + 150), fill(wood))
    c.drawRect(_R(l + 70, b - 300, r - 70, b - 230), fill(wood))
    for k in range(15):
        x = l + 120 + k * (r - l - 240) / 14
        c.drawRect(_R(x - 14, t + 150, x + 14, b - 300), fill(shade(wood, 0.08)))
    c.drawPath(rrect(l + 90, b - 420, r - 90, b - 300, 10), fill("#f4ece0"))
    c.drawRect(_R(2600, 120, 3340, 1100), fill("#f2ead8"))
    c.drawLine(2600, 610, 3340, 610, stroke("#d8ccb8", 5))
    c.drawRect(_R(2600, 120, 3340, 1100), stroke("#d8ccb8", 8))
    c.drawRect(_R(0, 0, 300, 160), fill("#2a2a2a"))
    c.drawRect(_R(20, 0, 280, 140), fill("#e8e0d0"))
    if tod == "dark":
        _night(c, 0.7, "#0c1020")
        glow(c, 2970, 600, 900, "#c8d8f0", 0.2)
    _vignette(c, 0.42)
    slots = {"rocking": _slot(3100, 1900, 1.0, pose="sit"), "left": _slot(800, 1950, 1.0), "center": _slot(2100, 1950, 1.0),
             "right": _slot(3100, 1950, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1950)


# =================================================================== registration
LIBRARY_SCENES = {
    "cua_penthouse_go": scene_cua_penthouse_go,
    "phong_khach_penthouse_dem": scene_phong_khach_penthouse_dem,
    "can_ho_2307": scene_can_ho_2307,
    "cua_can_ho_sofa_chan": scene_cua_can_ho_sofa_chan,
    "phong_ngu_anh_cuoi": scene_phong_ngu_anh_cuoi,
    "hanh_lang_tang_23": scene_hanh_lang_tang_23,
    "hanh_lang_cua_2307": scene_hanh_lang_cua_2307,
    "ban_cong_song_cau_day": scene_ban_cong_song_cau_day,
    "cau_thang_thoat_hiem_10": scene_cau_thang_thoat_hiem_10,
    "phong_tam_gach_trang": scene_phong_tam_gach_trang,
    "sanh_tiec_cuoi": scene_sanh_tiec_cuoi,
    "thang_may_inox": scene_thang_may_inox,
    "phong_em_be_noi": scene_phong_em_be_noi,
}

LIBRARY_TAGS = {
    "cua_penthouse_go": ["penthouse", "cửa đôi gỗ", "hành lang sang trọng", "gương tròn", "đèn tường", "xích cửa",
                         "penthouse door", "double wooden door", "luxury hallway", "round mirror", "sconce", "door chain"],
    "phong_khach_penthouse_dem": ["penthouse", "phòng khách", "kính lớn", "thành phố đêm", "đèn trời", "quầy bar", "sofa",
                                  "penthouse lounge", "glass wall", "city night", "sky lanterns", "bar", "sofa"],
    "can_ho_2307": ["căn hộ", "chung cư", "phòng 2307", "bếp nhỏ", "chai nước", "ảnh cưới", "sofa xám",
                    "condo", "apartment", "room 2307", "kitchenette", "water bottles", "wedding photo", "grey sofa"],
    "cua_can_ho_sofa_chan": ["cửa căn hộ", "chặn cửa", "sofa chặn cửa", "xích cửa", "mắt thần", "tủ giày",
                             "apartment door", "barricade", "sofa against door", "door chain", "peephole"],
    "phong_ngu_anh_cuoi": ["phòng ngủ", "giường đôi", "ảnh cưới", "đèn ngủ", "điều hoà", "túi xách",
                           "bedroom", "double bed", "wedding photo", "bedside lamp", "air conditioner"],
    "hanh_lang_tang_23": ["hành lang", "chung cư", "tầng 23", "lối thoát hiểm", "cửa phòng", "phối cảnh",
                          "corridor", "condo hallway", "23rd floor", "exit sign", "room doors", "red alarm"],
    "hanh_lang_cua_2307": ["hành lang", "cửa phòng 2307", "2305", "2309", "đèn tường", "corridor", "room 2307",
                           "apartment doors", "hallway side view"],
    "ban_cong_song_cau_day": ["ban công", "sông", "cầu dây văng", "thành phố", "trực thăng", "đèn trời", "bình minh",
                              "balcony", "river", "cable-stayed bridge", "skyline", "helicopter", "sky lanterns", "dawn"],
    "cau_thang_thoat_hiem_10": ["cầu thang thoát hiểm", "tầng 10", "phòng điện", "vòi chữa cháy", "bình cứu hoả",
                                "fire stairwell", "floor 10", "electrical room", "fire hose", "extinguisher", "emergency"],
    "phong_tam_gach_trang": ["phòng tắm", "nhà vệ sinh", "gạch men", "gương", "bồn rửa", "bồn cầu", "tường nứt",
                             "bathroom", "toilet", "tiles", "mirror", "sink", "cracked wall"],
    "sanh_tiec_cuoi": ["tiệc cưới", "sảnh tiệc", "sân khấu", "cổng bóng bay", "đèn chùm", "bánh cưới", "bàn tròn",
                       "wedding hall", "banquet", "stage", "balloon arch", "chandelier", "wedding cake", "round tables"],
    "thang_may_inox": ["thang máy", "inox", "bảng nút", "tầng 23", "elevator", "lift", "steel", "floor display"],
    "phong_em_be_noi": ["phòng em bé", "nôi", "ghế bập bênh", "cửa sổ", "nursery", "crib", "rocking chair", "baby room"],
}

TOD_VI = {"red": "đèn báo động đỏ", "lanterns": "ban đêm, đèn trời"}
TOD_EN = {"red": "red emergency light", "lanterns": "night, floating sky lanterns"}
TOD_SCHEMA = {"red": "night", "lanterns": "night"}
TOD_FLOW = {"red": "dark, red emergency lighting", "lanterns": "night sky full of glowing sky lanterns"}
