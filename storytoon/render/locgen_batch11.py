"""Batch-11 library locations (provenance 'procedural_library'): a northern mountain village for folk-horror stories.

  lang_mien_nui          panorama of a mountain village: layered ridges, terraced fields, wooden houses, smoke
  duong_nui_vao_lang     dirt mountain road winding into the village (cliff side, pines, wooden post)
  nha_go_mien_nui        a mountain family's wooden house, outside: porch, yard, firewood, water jar
  nha_go_mien_nui_trong  inside that house: plank walls, fire hearth with a pot, ancestor shelf, low table, mat
  nha_truong_thon        inside the village head's house: altar cabinet, tea table, wooden chairs, wall clock
  nha_ong_ba             inside a poor old man's hut: bamboo walls, thatch, hearth, dried corn, sleeping bench
  mieu_than_nui          a small old mountain-god shrine, outside: stone steps, mossy curved roof, old trees
  mieu_than_nui_trong    inside the shrine: altar, wooden mountain-god statue, incense bowl, oil lamps, blanket
  cong_lang_cay_da       village gate (tiled arch, no text) beside a huge ancient banyan
  bai_da_rung            clearing of big boulders deep in the forest, a flat stone slab, ferns, light shafts
  phong_nha_nghi         small-town guesthouse room: double bed, TV, air conditioner, mirror, curtains
  nghia_trang_suon_nui   hillside cemetery: graves on terraces up a slope, pines, mountains behind

Flat side-view vector drawings in skia (original), same look as batch 10 (soft gradients, no outlines, flat far
silhouettes, glow() for lights). No baked text. Outdoors: day / dusk / night / fog; indoors: day / night / dark.
Registered into locgen.LIBRARY_SCENES / LIBRARY_TAGS at the end of locgen (like batches 5, 7-10).
"""
from __future__ import annotations

import math
import random

import skia

from .locgen import H, W, Scene, _R, _vignette, glow, lin_paint, new_surface
from .locgen_batch10 import (FAR, GRASS, GROUND, WOOD, _bamboo, _banyan, _fog_veil, _grass, _grave, _incense, _mist,
                             _night_veil, _sky, _slot, _t)
from .skutil import fill, oval, poly, rrect, shade, stroke

# =================================================================== palettes
# dãy núi xa -> gần (mỗi thời điểm 4 lớp)
RIDGE = {
    "day": ["#a9bcc4", "#8aa3a6", "#6a8a7a", "#4e6e52"],
    "dusk": ["#8a6c8c", "#6a5476", "#4c3e5e", "#33293f"],
    "night": ["#1a2540", "#141d34", "#0f1628", "#0b101e"],
    "fog": ["#c9c9c2", "#b8b9b1", "#a2a59b", "#8c9184"],
}
PINE = {"day": "#3e5c40", "dusk": "#2e2838", "night": "#0c1220", "fog": "#7e8676"}
ROOF = {"day": "#4a4440", "dusk": "#3a3038", "night": "#141826", "fog": "#7c7a74"}
WALL = {"day": "#8a6a4a", "dusk": "#5e4646", "night": "#262634", "fog": "#8e8476"}
STONE = {"day": "#9c9a90", "dusk": "#6e6470", "night": "#343c50", "fog": "#a4a29a"}
INDOOR_TODS = ("day", "night", "dark")


def _ti(tod: str) -> str:
    return tod if tod in INDOOR_TODS else "night"


# =================================================================== outdoor pieces
def _ridge(c, base_y, amp, col, seed, top_a=1.0, n=7) -> None:
    """Một dãy núi: đường sống lưng ngẫu nhiên mượt, tô kín xuống dưới."""
    rng = random.Random(seed)
    pts = []
    for k in range(n + 1):
        x = -200 + (W + 400) * k / n
        pts.append((x, base_y - amp * rng.uniform(0.35, 1.0)))
    p = skia.Path()
    p.moveTo(pts[0][0], H)
    p.lineTo(*pts[0])
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        mx = (x0 + x1) / 2
        p.cubicTo(mx, y0, mx, y1, x1, y1)
    p.lineTo(pts[-1][0], H)
    p.close()
    c.drawPath(p, fill(col, top_a))


def _mountains(c, tod, hz, seed=1, amp=520) -> None:
    cols = RIDGE[tod]
    for k, col in enumerate(cols):
        _ridge(c, hz - 120 + k * 120, amp * (1.0 - k * 0.18), col, seed + k * 7)
        if tod == "fog" and k < 3:
            _mist(c, hz - 60 + k * 120, 120, 0.35, seed=seed + 40 + k, n=7)


def _pine(c, x, gy, h, col) -> None:
    c.drawRect(_R(x - h * 0.025, gy - h * 0.25, x + h * 0.025, gy), fill(shade(col, -0.25)))
    for k in range(4):
        w = h * (0.34 - k * 0.07)
        top = gy - h * (0.32 + k * 0.2)
        c.drawPath(poly([(x - w, top + h * 0.26), (x + w, top + h * 0.26), (x, top - h * 0.1)]), fill(shade(col, k * 0.04)))


def _pines(c, x0, x1, gy, h, col, n, seed) -> None:
    rng = random.Random(seed)
    for _ in range(n):
        _pine(c, rng.uniform(x0, x1), gy + rng.uniform(-20, 20), h * rng.uniform(0.7, 1.15), col)


def _terraces(c, x0, x1, y0, y1, tod, seed=3) -> None:
    """Ruộng bậc thang: các dải cong xếp chồng trên sườn đồi."""
    base = {"day": "#8aa65a", "dusk": "#5e5a50", "night": "#18243a", "fog": "#a6ad94"}[tod]
    rng = random.Random(seed)
    n = 9
    for k in range(n):
        ya = y0 + (y1 - y0) * k / n
        yb = y0 + (y1 - y0) * (k + 1) / n
        p = skia.Path()
        p.moveTo(x0, ya + rng.uniform(-10, 10))
        p.cubicTo(x0 + (x1 - x0) * 0.3, ya - 30, x0 + (x1 - x0) * 0.7, ya + 30, x1, ya + rng.uniform(-10, 10))
        p.lineTo(x1, yb)
        p.cubicTo(x0 + (x1 - x0) * 0.7, yb + 30, x0 + (x1 - x0) * 0.3, yb - 30, x0, yb)
        p.close()
        c.drawPath(p, fill(shade(base, (k % 2) * 0.06 - 0.03)))
        c.drawLine(x0, yb, x1, yb, stroke(shade(base, -0.25), 4, 0.5))


def _house(c, x, gy, w, tod, lit=False, seed=1, stilt=False) -> None:
    """Nhà gỗ miền núi (xa / trung cảnh): tường ván, mái ngói âm dương sẫm dốc, cửa sổ sáng ban đêm."""
    rng = random.Random(seed)
    wall = shade(WALL[tod], rng.uniform(-0.06, 0.06))
    roof = shade(ROOF[tod], rng.uniform(-0.05, 0.05))
    hw = w * 0.42
    floor = gy - (w * 0.18 if stilt else 0)
    if stilt:
        for dx in (-0.36, -0.12, 0.12, 0.36):
            c.drawRect(_R(x + dx * w - w * 0.015, floor, x + dx * w + w * 0.015, gy), fill(shade(wall, -0.25)))
    c.drawRect(_R(x - hw, floor - w * 0.36, x + hw, floor), fill(wall))
    for k in range(1, 7):
        xx = x - hw + 2 * hw * k / 7
        c.drawLine(xx, floor - w * 0.36, xx, floor, stroke(shade(wall, -0.15), max(2.0, w * 0.006), 0.7))
    c.drawPath(poly([(x - w * 0.56, floor - w * 0.33), (x + w * 0.56, floor - w * 0.33), (x + w * 0.3, floor - w * 0.62),
                     (x - w * 0.3, floor - w * 0.62)]), fill(roof))
    c.drawLine(x - w * 0.3, floor - w * 0.62, x + w * 0.3, floor - w * 0.62, stroke(shade(roof, 0.2), max(3.0, w * 0.012)))
    win = "#ffcf7a" if lit else shade(wall, -0.35)
    c.drawRect(_R(x + hw * 0.25, floor - w * 0.26, x + hw * 0.62, floor - w * 0.12), fill(win))
    c.drawRect(_R(x - hw * 0.45, floor - w * 0.28, x - hw * 0.1, floor), fill(shade(wall, -0.4)))
    if lit:
        glow(c, x + hw * 0.43, floor - w * 0.19, w * 0.35, "#ffb85a", 0.45)


def _smoke(c, x, y, h, a=0.35, col="#d8d6d0") -> None:
    p = skia.Path()
    p.moveTo(x, y)
    p.cubicTo(x + h * 0.15, y - h * 0.3, x - h * 0.15, y - h * 0.6, x + h * 0.1, y - h)
    c.drawPath(p, _stroke_blur(col, h * 0.06, a, h * 0.03))


def _stroke_blur(col, w, a, sigma) -> skia.Paint:
    p = stroke(col, w, a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    return p


def _rock(c, x, gy, w, h, col, seed=1, moss=False) -> None:
    """Tảng đá: đa giác bo tròn, mặt trên sáng, chân tối; rêu tuỳ chọn."""
    rng = random.Random(seed)
    pts = []
    n = 9
    for k in range(n):
        a = math.pi + math.pi * k / (n - 1)
        r = rng.uniform(0.85, 1.05)
        pts.append((x + math.cos(a) * w / 2 * r, gy + math.sin(a) * h * r))
    p = skia.Path()
    p.moveTo(x - w / 2, gy)
    for px, py in pts:
        p.lineTo(px, py)
    p.lineTo(x + w / 2, gy)
    p.close()
    c.drawPath(oval(x, gy + 6, w * 0.55, h * 0.08), fill("#000000", 0.25))
    c.drawPath(p, lin_paint((0, gy - h), (0, gy), [shade(col, 0.16), shade(col, -0.22)]))
    c.drawPath(oval(x - w * 0.12, gy - h * 0.78, w * 0.22, h * 0.08), fill("#ffffff", 0.08))
    for _ in range(3):
        cx = x + rng.uniform(-w * 0.3, w * 0.3)
        c.drawLine(cx, gy - h * rng.uniform(0.3, 0.8), cx + rng.uniform(-30, 30), gy - h * rng.uniform(0.05, 0.3),
                   stroke(shade(col, -0.3), max(2.0, w * 0.006), 0.6))
    if moss:
        c.drawPath(oval(x + w * 0.05, gy - h * 0.86, w * 0.3, h * 0.1), fill("#4e6a3a", 0.55))


def _fern(c, x, gy, s, col, seed=1) -> None:
    rng = random.Random(seed)
    for k in range(7):
        a = math.radians(-160 + k * 23 + rng.uniform(-6, 6))
        L = s * rng.uniform(0.7, 1.0)
        ex, ey = x + math.cos(a) * L, gy + math.sin(a) * L * 0.8
        p = skia.Path()
        p.moveTo(x, gy)
        p.quadTo(x + math.cos(a) * L * 0.5, gy + math.sin(a) * L * 0.8 - L * 0.15, ex, ey)
        c.drawPath(p, stroke(col, max(3.0, s * 0.04)))
        for j in range(1, 7):
            f = j / 7
            px_, py_ = x + (ex - x) * f, gy + (ey - gy) * f - L * 0.12 * math.sin(f * math.pi)
            ll = s * 0.12 * (1 - f * 0.6)
            c.drawLine(px_, py_, px_ + ll * 0.6, py_ - ll * 0.5, stroke(col, max(2.0, s * 0.025)))
            c.drawLine(px_, py_, px_ - ll * 0.6, py_ - ll * 0.5, stroke(col, max(2.0, s * 0.025)))


def _post(c, x, gy, h, col) -> None:
    """Cột mốc gỗ có tấm ván trơn (không chữ)."""
    c.drawRect(_R(x - 14, gy - h, x + 14, gy), fill(shade(col, -0.2)))
    c.drawPath(poly([(x - 10, gy - h * 0.92), (x + 230, gy - h * 0.95), (x + 260, gy - h * 0.86), (x + 230, gy - h * 0.77),
                     (x - 10, gy - h * 0.76)]), fill(col))
    c.drawLine(x + 20, gy - h * 0.86, x + 200, gy - h * 0.87, stroke(shade(col, -0.3), 6, 0.5))


def _curved_roof(c, cx, y, w, h, col, tip=None) -> None:
    """Mái cong đầu đao: thân mái thang + hai đầu hất lên."""
    tip = tip or shade(col, 0.15)
    p = skia.Path()
    p.moveTo(cx - w / 2, y)
    p.quadTo(cx - w * 0.42, y - h * 0.15, cx - w * 0.32, y - h)
    p.lineTo(cx + w * 0.32, y - h)
    p.quadTo(cx + w * 0.42, y - h * 0.15, cx + w / 2, y)
    p.quadTo(cx, y + h * 0.12, cx - w / 2, y)
    p.close()
    c.drawPath(p, fill(col))
    for sgn in (-1, 1):
        q = skia.Path()
        q.moveTo(cx + sgn * w * 0.42, y - h * 0.05)
        q.quadTo(cx + sgn * w * 0.56, y - h * 0.02, cx + sgn * w * 0.6, y - h * 0.38)
        c.drawPath(q, stroke(tip, max(5.0, w * 0.018)))
    c.drawLine(cx - w * 0.33, y - h, cx + w * 0.33, y - h, stroke(shade(col, -0.2), max(6.0, w * 0.025)))


def _shrine_building(c, cx, gy, s, tod, lit) -> None:
    """Miếu nhỏ: nền đá 3 bậc, tường vôi cũ loang rêu, cửa gỗ đỏ bạc màu, mái cong rêu phong."""
    st = STONE[tod]
    lime = {"day": "#d8cdb4", "dusk": "#9c8a8e", "night": "#3a4256", "fog": "#cfc8b8"}[tod]
    red = {"day": "#8a3a2e", "dusk": "#5e2e34", "night": "#2a1e28", "fog": "#8e5a50"}[tod]
    for k in range(3):                                                                       # bậc đá
        w = (980 - k * 90) * s
        y = gy - k * 46 * s
        c.drawRect(_R(cx - w / 2, y - 46 * s, cx + w / 2, y), fill(shade(st, -0.06 * k)))
        c.drawRect(_R(cx - w / 2, y - 46 * s, cx + w / 2, y - 38 * s), fill(shade(st, 0.15)))
    base = gy - 138 * s
    c.drawRect(_R(cx - 380 * s, base - 520 * s, cx + 380 * s, base), fill(lime))
    rng = random.Random(7)
    for _ in range(9):                                                                       # loang ố, rêu
        c.drawPath(oval(cx + rng.uniform(-330, 330) * s, base - rng.uniform(40, 480) * s, rng.uniform(30, 90) * s,
                        rng.uniform(16, 40) * s), fill("#5a6a46" if rng.random() < 0.5 else "#7a6a52", 0.25))
    c.drawRect(_R(cx - 150 * s, base - 380 * s, cx + 150 * s, base), fill(red))                # cửa
    c.drawLine(cx, base - 380 * s, cx, base, stroke(shade(red, -0.35), 6 * s))
    for sgn in (-1, 1):
        c.drawCircle(cx + sgn * 22 * s, base - 190 * s, 9 * s, fill("#c8a050"))
    if lit:
        c.drawRect(_R(cx - 26 * s, base - 380 * s, cx + 26 * s, base), fill("#ffbf6a", 0.85))  # khe cửa hé, đèn trong
        glow(c, cx, base - 150 * s, 260 * s, "#ffa84a", 0.5)
    for sgn in (-1, 1):                                                                      # cột + câu đối trơn
        c.drawRect(_R(cx + sgn * 300 * s - 26 * s, base - 520 * s, cx + sgn * 300 * s + 26 * s, base), fill(shade(red, -0.1)))
        c.drawRect(_R(cx + sgn * 230 * s - 36 * s, base - 420 * s, cx + sgn * 230 * s + 36 * s, base - 80 * s),
                   fill(shade(lime, -0.25)))
    c.drawRect(_R(cx - 120 * s, base - 470 * s, cx + 120 * s, base - 405 * s), fill(shade(red, -0.2)))  # hoành phi trơn
    roof = {"day": "#5a5a4e", "dusk": "#3e3440", "night": "#161a28", "fog": "#7e7e74"}[tod]
    _curved_roof(c, cx, base - 500 * s, 1000 * s, 260 * s, roof)
    c.drawPath(oval(cx - 200 * s, base - 620 * s, 120 * s, 22 * s), fill("#4e6a3a", 0.45))        # rêu trên mái
    _incense(c, cx, gy + 4 * s, s * 1.6, lit)


def _veils(c, tod, y) -> None:
    _fog_veil(c, tod, y)
    _night_veil(c, tod, 0.2)


# =================================================================== 1. mountain village panorama
def scene_lang_mien_nui(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 900
    _sky(c, tod, HZ)
    _mountains(c, tod, HZ, seed=3)
    # sườn đồi có ruộng bậc thang + nhà làng
    hill = skia.Path()
    hill.moveTo(0, 1250)
    hill.cubicTo(900, 1120, 2400, 1180, W, 1100)
    hill.lineTo(W, H)
    hill.lineTo(0, H)
    hill.close()
    c.drawPath(hill, fill(shade(RIDGE[tod][3], 0.05)))
    _terraces(c, 0, 1500, 1260, 1560, tod, seed=4)
    _terraces(c, 2500, W, 1160, 1480, tod, seed=5)
    lit = tod in ("night", "dusk")
    rng = random.Random(9)
    for x, y, w in ((1650, 1330, 300), (1980, 1300, 260), (2280, 1350, 320), (1400, 1450, 240), (2600, 1480, 280),
                    (3000, 1420, 240), (1850, 1520, 330), (800, 1580, 260), (3350, 1560, 300)):
        _house(c, x, y, w, tod, lit=lit and rng.random() < 0.7, seed=int(x), stilt=rng.random() < 0.4)
        if tod != "night" and rng.random() < 0.5:
            _smoke(c, x + w * 0.2, y - w * 0.62, 220, 0.3)
    _pines(c, 0, 600, 1280, 260, PINE[tod], 8, 11)
    _pines(c, 3300, W, 1150, 240, PINE[tod], 7, 12)
    # sườn gần (nơi nhân vật đứng nhìn xuống làng)
    near = skia.Path()
    near.moveTo(0, 1760)
    near.cubicTo(1200, 1700, 2600, 1780, W, 1720)
    near.lineTo(W, H)
    near.lineTo(0, H)
    near.close()
    c.drawPath(near, lin_paint((0, 1720), (0, H), [GROUND[tod], shade(GROUND[tod], -0.32)]))
    _grass(c, 0, W, 1760, 2150, 160, 13, GRASS[tod])
    _pine(c, 260, 1900, 820, shade(PINE[tod], -0.05))
    _pine(c, 3620, 1880, 760, shade(PINE[tod], -0.05))
    _veils(c, tod, 1050)
    _vignette(c, 0.36)
    slots = {"far_left": _slot(700, 1930, 0.95), "left": _slot(1150, 1950, 1.0), "center": _slot(1920, 1960, 1.0),
             "right": _slot(2700, 1950, 1.0), "far_right": _slot(3200, 1930, 0.95)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1960)


# =================================================================== 2. mountain road into the village
def scene_duong_nui_vao_lang(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 980
    _sky(c, tod, HZ)
    _mountains(c, tod, HZ, seed=21, amp=600)
    lit = tod in ("night", "dusk")
    for x, y, w in ((2950, 1180, 170), (3150, 1200, 150), (3350, 1170, 160)):               # làng xa cuối đường
        _house(c, x, y, w, tod, lit=lit, seed=int(x))
    # vách núi bên trái
    cliff = poly([(0, 500), (420, 620), (760, 900), (980, 1300), (1100, 1700), (1000, H), (0, H)])
    rock = STONE[tod]
    c.drawPath(cliff, lin_paint((0, 500), (1100, H), [shade(rock, 0.05), shade(rock, -0.35)]))
    rng = random.Random(23)
    for _ in range(14):
        y = rng.uniform(650, 2000)
        c.drawLine(rng.uniform(80, 700), y, rng.uniform(300, 1000), y + rng.uniform(-40, 60), stroke(shade(rock, -0.3), 6, 0.5))
    _fern(c, 900, 1720, 220, GRASS[tod], seed=3)
    _fern(c, 620, 2050, 260, GRASS[tod], seed=4)
    # sườn dốc phải + đường đất uốn lượn
    slope = poly([(1000, 1250), (W, 1120), (W, H), (1000, H)])
    c.drawPath(slope, fill(shade(RIDGE[tod][3], 0.06)))
    _pines(c, 2300, W, 1240, 300, PINE[tod], 9, 25)
    road = {"day": "#b89a6e", "dusk": "#7a6064", "night": "#2c3244", "fog": "#b2a690"}[tod]
    p = skia.Path()
    p.moveTo(980, H)
    p.cubicTo(1400, 1800, 2700, 1500, 2860, 1210)
    p.lineTo(2960, 1210)
    p.cubicTo(2950, 1560, 2600, 1900, 3200, H)
    p.close()
    c.drawPath(p, lin_paint((0, 1210), (0, H), [shade(road, 0.08), shade(road, -0.15)]))
    for k in range(18):                                                                      # vệt bánh xe
        f = k / 18
        c.drawPath(oval(1500 + f * 1300 + rng.uniform(-60, 60), 2050 - f * 820, 70 * (1 - f) + 16, 8 * (1 - f) + 2),
                   fill(shade(road, -0.25), 0.5))
    _grass(c, 1000, W, 1250, H, 160, 26, GRASS[tod])
    _post(c, 3300, 1980, 520, WOOD[tod])
    _pine(c, 3700, 2100, 900, shade(PINE[tod], -0.06))
    _veils(c, tod, 1150)
    _vignette(c, 0.38)
    slots = {"left": _slot(1500, 2010, 1.0), "center": _slot(1950, 1960, 0.97), "right": _slot(2550, 1990, 1.0),
             "far_left": _slot(1250, 2060, 1.0), "far_right": _slot(2950, 2020, 1.0),
             "far_center": _slot(2700, 1500, 0.55)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1990)


# =================================================================== 3. mountain wooden house, outside
def _water_jar(c, x, gy, s, col) -> None:
    c.drawPath(oval(x, gy - 150 * s, 120 * s, 150 * s), fill(col))
    c.drawPath(oval(x, gy - 290 * s, 90 * s, 22 * s), fill(shade(col, -0.35)))
    c.drawPath(oval(x - 40 * s, gy - 200 * s, 22 * s, 70 * s), fill("#ffffff", 0.1))


def _firewood(c, l, r, gy, h, col) -> None:
    rows = int(h / 46)
    for k in range(rows):
        y = gy - 46 * k - 23
        x = l + (23 if k % 2 else 0)
        while x < r:
            c.drawCircle(x, y, 22, fill(shade(col, 0.1)))
            c.drawCircle(x, y, 10, fill(shade(col, 0.3)))
            x += 46


def scene_nha_go_mien_nui(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 1000
    _sky(c, tod, HZ)
    _mountains(c, tod, HZ, seed=31)
    _bamboo(c, 300, 1500, 900, FAR[tod], n=10, seed=32)
    lit = tod in ("night", "dusk")
    wall, roof = WALL[tod], ROOF[tod]
    gy = 1880
    # nền đá + nhà
    c.drawRect(_R(700, gy - 90, 3300, gy), fill(STONE[tod]))
    c.drawRect(_R(700, gy - 90, 3300, gy - 76), fill(shade(STONE[tod], 0.18)))
    top = 820
    c.drawRect(_R(820, top, 3180, gy - 90), fill(wall))
    for k in range(1, 26):
        x = 820 + k * (2360 / 26)
        c.drawLine(x, top, x, gy - 90, stroke(shade(wall, -0.14), 6, 0.6))
    for x in (820, 1500, 2500, 3180):                                                        # cột
        c.drawRect(_R(x - 34, top - 20, x + 34, gy - 90), fill(shade(wall, -0.22)))
    c.drawPath(poly([(560, top + 40), (3440, top + 40), (2900, 300), (1100, 300)]), fill(roof))  # mái
    for k in range(1, 30):                                                                   # rãnh ngói
        x0 = 560 + k * (2880 / 30)
        x1 = 1100 + k * (1800 / 30)
        c.drawLine(x0, top + 40, x1, 300, stroke(shade(roof, 0.12), 6, 0.6))
    c.drawRect(_R(560, top + 20, 3440, top + 60), fill(shade(roof, -0.2)))
    # cửa chính mở + cửa sổ chấn song
    door = "#ffc878" if lit else shade(wall, -0.5)
    c.drawRect(_R(1720, 1150, 2280, gy - 90), fill(door))
    if lit:
        glow(c, 2000, 1500, 600, "#ffb054", 0.45)
    for x0 in (1050, 2620):
        c.drawRect(_R(x0, 1150, x0 + 330, 1480), fill("#ffc878" if lit else shade(wall, -0.45)))
        for k in range(1, 6):
            c.drawLine(x0 + k * 55, 1150, x0 + k * 55, 1480, stroke(shade(wall, -0.25), 14))
    # hiên: củi, chum nước, chổi
    _firewood(c, 2900, 3160, gy - 90, 360, WOOD[tod])
    _water_jar(c, 900, gy, 1.0, {"day": "#7a5a3c", "dusk": "#5a4040", "night": "#2a2a36", "fog": "#7a6e60"}[tod])
    if tod != "night":
        _smoke(c, 2700, 300, 420, 0.3)
    # sân đất
    c.drawRect(_R(0, gy, W, H), lin_paint((0, gy), (0, H), [GROUND[tod], shade(GROUND[tod], -0.3)]))
    _grass(c, 0, W, gy + 10, H, 120, 33, GRASS[tod])
    _bamboo(c, 3650, gy + 40, 1100, shade(FAR[tod], -0.05), n=9, seed=34)
    _veils(c, tod, 1100)
    _vignette(c, 0.38)
    slots = {"door": _slot(2000, 2000, 1.0), "left": _slot(1250, 2010, 1.0), "center": _slot(1950, 2020, 1.0),
             "right": _slot(2700, 2010, 1.0), "far_left": _slot(600, 2000, 1.0), "far_right": _slot(3200, 2010, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=2020)


# =================================================================== indoor pieces
def _planks(c, l, t, r, b, col, seed=1, vertical=True, n=None) -> None:
    c.drawRect(_R(l, t, r, b), fill(col))
    rng = random.Random(seed)
    if vertical:
        k = n or int((r - l) / 150)
        for i in range(1, k):
            x = l + (r - l) * i / k
            c.drawLine(x, t, x, b, stroke(shade(col, -0.22), 6, 0.8))
            if rng.random() < 0.4:
                c.drawPath(oval(x - 70, rng.uniform(t + 100, b - 100), 16, 26), fill(shade(col, -0.18), 0.7))
    else:
        k = n or int((b - t) / 120)
        for i in range(1, k):
            y = t + (b - t) * i / k
            c.drawLine(l, y, r, y, stroke(shade(col, -0.22), 6, 0.8))


def _beams(c, col) -> None:
    c.drawRect(_R(0, 0, W, 120), fill(shade(col, -0.35)))
    for x in (60, 1340, 2560, 3780):
        c.drawRect(_R(x - 42, 0, x + 42, 1960), fill(shade(col, -0.28)))
    c.drawRect(_R(0, 110, W, 170), fill(shade(col, -0.3)))


def _hearth(c, x, gy, lit) -> None:
    """Bếp củi giữa nhà: viền đá, ba ông đầu rau, nồi gang, lửa + khói."""
    for k in range(7):
        c.drawPath(oval(x - 300 + k * 100, gy - 20, 60, 34), fill("#6a6460"))
    c.drawPath(oval(x, gy - 30, 300, 40), fill("#2a2420"))
    for dx in (-90, 0, 90):
        c.drawPath(rrect(x + dx - 26, gy - 150, x + dx + 26, gy - 40, 12), fill("#5a5450"))
    if lit:
        glow(c, x, gy - 120, 520, "#ff9a40", 0.7)
        for k, (dx, h) in enumerate(((-40, 120), (10, 170), (55, 110))):
            f = poly([(x + dx - 34, gy - 50), (x + dx + 34, gy - 50), (x + dx, gy - 50 - h)])
            c.drawPath(f, fill("#ff8a2a" if k != 1 else "#ffc04a"))
    c.drawPath(oval(x, gy - 200, 150, 40), fill("#1e1e22"))                                   # nồi
    c.drawPath(rrect(x - 150, gy - 300, x + 150, gy - 190, 40), fill("#26262a"))
    c.drawPath(oval(x, gy - 300, 150, 30), fill("#3a3a40"))
    _smoke(c, x, gy - 330, 600, 0.25 if lit else 0.12)


def _ancestor_shelf(c, x, y, w, lit, rich=False) -> None:
    """Bàn thờ treo trên vách: kệ gỗ, bát hương, khung ảnh trơn, đèn dầu nhỏ, mâm quả."""
    c.drawRect(_R(x - w / 2, y, x + w / 2, y + 40), fill("#5a3018" if not rich else "#6a2a18"))
    c.drawRect(_R(x - w / 2 + 30, y + 40, x - w / 2 + 70, y + 140), fill("#4a2814"))
    c.drawRect(_R(x + w / 2 - 70, y + 40, x + w / 2 - 30, y + 140), fill("#4a2814"))
    if rich:
        c.drawRect(_R(x - w / 2 - 20, y - 620, x + w / 2 + 20, y - 560), fill("#7a2a1a"))       # hoành phi trơn
        c.drawRect(_R(x - w / 2 + 20, y - 600, x + w / 2 - 20, y - 576), fill("#c8a050", 0.8))
    for dx in (-w * 0.3, w * 0.3):                                                           # khung ảnh trơn
        c.drawRect(_R(x + dx - 70, y - 220, x + dx + 70, y - 30), fill("#2a1a10"))
        c.drawRect(_R(x + dx - 54, y - 204, x + dx + 54, y - 46), fill("#8a8478"))
    _incense(c, x, y, 1.3, lit)
    c.drawPath(oval(x + w * 0.16, y - 30, 70, 30), fill("#d8a040"))                            # mâm quả
    for dx in (-30, 0, 30):
        c.drawCircle(x + w * 0.16 + dx, y - 60, 26, fill("#e07a2a" if dx else "#c8c040"))
    if lit:
        glow(c, x, y - 120, 360, "#ff9a4a", 0.35)


def _low_table(c, x, gy, w, col) -> None:
    c.drawRect(_R(x - w / 2, gy - 190, x + w / 2, gy - 160), fill(col))
    c.drawRect(_R(x - w / 2, gy - 160, x + w / 2, gy - 150), fill(shade(col, -0.25)))
    for dx in (-w / 2 + 30, w / 2 - 50):
        c.drawRect(_R(x + dx, gy - 150, x + dx + 20, gy), fill(shade(col, -0.2)))


def _mat(c, l, r, gy, col="#c8b07a") -> None:
    c.drawPath(poly([(l + 60, gy - 40), (r - 60, gy - 40), (r, gy + 50), (l, gy + 50)]), fill(col))
    for k in range(1, 14):
        x0 = l + 60 + (r - l - 120) * k / 14
        x1 = l + (r - l) * k / 14
        c.drawLine(x0, gy - 40, x1, gy + 50, stroke(shade(col, -0.15), 4, 0.7))


def _dark(c, tod) -> None:
    if tod == "night":
        c.drawRect(_R(0, 0, W, H), fill("#0e1424", 0.45))
    elif tod == "dark":
        c.drawRect(_R(0, 0, W, H), fill("#080b14", 0.66))


def _window(c, l, t, r, b, tod, wall) -> None:
    sky = {"day": "#cfe0e6", "night": "#16203a", "dark": "#0c1222"}[tod]
    c.drawRect(_R(l, t, r, b), fill(sky))
    if tod == "day":                      # dãy núi ngoài cửa sổ, chỉ trong khung cửa
        c.save()
        c.clipRect(_R(l, t, r, b))
        _ridge(c, b - 40, 120, "#8aa3a6", 5)
        c.restore()
    c.drawRect(_R(l - 30, t - 30, r + 30, t), fill(shade(wall, -0.3)))
    c.drawRect(_R(l - 30, b, r + 30, b + 30), fill(shade(wall, -0.3)))
    for k in range(1, 5):
        x = l + (r - l) * k / 5
        c.drawLine(x, t, x, b, stroke(shade(wall, -0.3), 16))


def _indoor_house(tod: str, style: str) -> Scene:
    """style: 'family' (nhà Mai), 'head' (nhà trưởng thôn), 'poor' (nhà ông Ba)."""
    tod = _ti(tod)
    s = new_surface()
    c = s.getCanvas()
    wall = {"family": "#8a6440", "head": "#946a44", "poor": "#9a8a62"}[style]
    floor = 1960
    if style == "poor":                                                                      # vách tre đan
        c.drawRect(_R(0, 0, W, floor), fill(wall))
        for y in range(0, floor, 46):
            for x in range(0 if (y // 46) % 2 else 46, W, 92):
                c.drawRect(_R(x, y, x + 46, y + 46), fill(shade(wall, -0.08)))
        c.drawPath(poly([(0, 0), (W, 0), (W, 260), (0, 260)]), fill("#7a6a3e"))
        for k in range(60):
            x = k * 66
            c.drawLine(x, 0, x + 40, 260, stroke("#5e5030", 6, 0.7))                         # mái tranh
    else:
        _planks(c, 0, 0, W, floor, wall, seed=3)
    _beams(c, wall)
    # sàn: đất nện (poor) hoặc ván
    if style == "poor":
        c.drawRect(_R(0, floor, W, H), lin_paint((0, floor), (0, H), ["#6a5a40", "#3e3424"]))
    else:
        c.drawRect(_R(0, floor, W, H), lin_paint((0, floor), (0, H), [shade(wall, -0.2), shade(wall, -0.45)]))
        for y in range(floor + 40, H, 70):
            c.drawLine(0, y, W, y, stroke(shade(wall, -0.5), 4, 0.6))
    lit = tod != "day"
    if style == "family":
        _window(c, 380, 560, 1060, 1100, tod, wall)
        _ancestor_shelf(c, 1950, 900, 760, lit)
        _hearth(c, 3050, floor + 30, True)
        _mat(c, 1100, 2500, floor + 40)
        _low_table(c, 1800, floor + 40, 560, "#6a4428")
        c.drawPath(oval(1720, floor - 170, 60, 18), fill("#e8e4da"))                          # bát, ấm
        c.drawPath(rrect(1850, floor - 250, 1950, floor - 160, 30), fill("#5a6a7a"))
        for x in (3500, 3600):                                                               # ngô khô treo
            c.drawPath(oval(x, 520, 40, 120), fill("#e0a83a"))
    elif style == "head":
        _window(c, 380, 560, 1060, 1100, tod, wall)
        c.drawRect(_R(1500, 1100, 2400, floor), fill("#5a2a18"))                               # tủ thờ
        c.drawRect(_R(1540, 1140, 2360, 1500), fill("#6e3420"))
        for x0 in (1540, 1950):
            c.drawRect(_R(x0 + 20, 1540, x0 + 390, floor - 40), fill("#6e3420"))
            c.drawCircle(x0 + 205, 1740, 14, fill("#c8a050"))
        _ancestor_shelf(c, 1950, 1100, 800, lit, rich=True)
        c.drawCircle(3000, 600, 120, fill("#6a4428"))                                         # đồng hồ treo
        c.drawCircle(3000, 600, 96, fill("#ece6d6"))
        c.drawLine(3000, 600, 3000, 530, stroke("#2a2a2a", 10))
        c.drawLine(3000, 600, 3050, 620, stroke("#2a2a2a", 8))
        c.drawRect(_R(2780, 860, 3220, 1160), fill("#5a3a22"))                                 # bằng khen trơn
        c.drawRect(_R(2810, 890, 3190, 1130), fill("#e6d8b0"))
        c.drawRect(_R(2860, 960, 3140, 980), fill("#b83a2a", 0.6))
        _low_table(c, 2950, floor, 700, "#5a3018")                                            # bàn trà + bộ ấm
        c.drawPath(rrect(2870, floor - 270, 2970, floor - 190, 30), fill("#e8e4da"))
        for dx in (-160, 120, 200):
            c.drawPath(rrect(2950 + dx - 26, floor - 230, 2950 + dx + 26, floor - 190, 8), fill("#e8e4da"))
    else:  # poor
        _hearth(c, 2600, floor + 30, True)
        c.drawRect(_R(400, floor - 380, 1400, floor - 330), fill("#6a5030"))                  # chõng tre
        for k in range(11):
            c.drawLine(420 + k * 90, floor - 330, 420 + k * 90, floor - 300, stroke("#5a4026", 10))
        for x in (440, 1360):
            c.drawRect(_R(x - 18, floor - 330, x + 18, floor), fill("#5a4026"))
        c.drawPath(rrect(480, floor - 470, 860, floor - 380, 30), fill("#8a7a6a"))              # chăn cũ cuộn
        for x in range(3150, 3700, 110):                                                     # ngô khô
            c.drawLine(x, 170, x, 360, stroke("#6a5a3a", 5))
            c.drawPath(oval(x, 420, 36, 90), fill("#e0a83a"))
        c.drawLine(1700, 1100, 1760, floor, stroke("#7a5a3a", 18))                            # gậy chống dựa vách
        c.drawPath(oval(1690, 1095, 40, 22), fill("#7a5a3a"))
        c.drawRect(_R(1950, 700, 2300, 1000), fill("#1a1a1e" if tod != "day" else "#cfe0e6"))  # ô cửa nhỏ
    _dark(c, tod)
    if lit:
        hx = {"family": 3050, "head": 1950, "poor": 2600}[style]
        glow(c, hx, floor - 200, 1100, "#ff9a4a", 0.35 if tod == "night" else 0.25)
    _vignette(c, 0.5)
    if style == "family":
        slots = {"left": _slot(700, floor + 20, 1.0), "center": _slot(1300, floor + 30, 1.0),
                 "right": _slot(2500, floor + 30, 1.0), "far_right": _slot(3500, floor + 20, 1.0),
                 "hearth": _slot(2700, floor + 30, 1.0)}
    elif style == "head":
        slots = {"left": _slot(700, floor + 20, 1.0), "center": _slot(1300, floor + 30, 1.0),
                 "right": _slot(2500, floor + 30, 1.0), "far_right": _slot(3500, floor + 20, 1.0)}
    else:
        slots = {"left": _slot(1550, floor + 20, 1.0), "center": _slot(2100, floor + 30, 1.0),
                 "right": _slot(3150, floor + 30, 1.0), "bench": _slot(900, floor + 10, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=floor + 30)


def scene_nha_go_mien_nui_trong(tod: str) -> Scene:
    return _indoor_house(tod, "family")


def scene_nha_truong_thon(tod: str) -> Scene:
    return _indoor_house(tod, "head")


def scene_nha_ong_ba(tod: str) -> Scene:
    return _indoor_house(tod, "poor")


# =================================================================== 4. mountain-god shrine, outside
def scene_mieu_than_nui(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 1000
    _sky(c, tod, HZ)
    _mountains(c, tod, HZ, seed=41)
    _pines(c, 0, W, 1150, 420, PINE[tod], 16, 42)
    lit = tod in ("night", "dusk")
    gy = 1860
    c.drawRect(_R(0, 1200, W, H), lin_paint((0, 1200), (0, H), [shade(GROUND[tod], 0.04), shade(GROUND[tod], -0.32)]))
    _banyan(c, 600, gy - 80, 0.9, FAR[tod] if tod != "day" else "#3e5a36", seed=44)
    _shrine_building(c, 2200, gy, 1.25, tod, lit)
    for x in (3350, 3650):
        _rock(c, x, gy + 40, 380, 260, STONE[tod], seed=x, moss=True)
    _grass(c, 0, W, gy - 40, H, 140, 45, GRASS[tod])
    _veils(c, tod, 1200)
    _vignette(c, 0.42)
    slots = {"left": _slot(1150, gy + 100, 1.0), "center": _slot(1700, gy + 110, 1.0),
             "right": _slot(2900, gy + 100, 1.0), "door": _slot(2200, gy - 175, 0.9),
             "far_left": _slot(700, gy + 80, 1.0), "far_right": _slot(3300, gy + 100, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=gy + 110)


# =================================================================== 5. mountain-god shrine, inside
def draw_mountain_god(c, cx, base, s, lit=True, dark=False) -> None:
    """Tượng thần núi bằng gỗ: ngồi xếp bằng trên bệ, áo choàng xếp nếp, mũ núi nhọn, mặt hiền mà lạnh,
    khăn điều đỏ phủ vai. s = 1 -> cao ~900 px."""
    wood = "#6a4024" if not dark else "#3a2418"
    hi = shade(wood, 0.22)
    lo = shade(wood, -0.3)
    c.drawPath(rrect(cx - 330 * s, base - 140 * s, cx + 330 * s, base, 14 * s), fill(lo))           # bệ
    c.drawRect(_R(cx - 360 * s, base - 160 * s, cx + 360 * s, base - 130 * s), fill(wood))
    body = skia.Path()                                                                       # thân ngồi
    body.moveTo(cx - 300 * s, base - 160 * s)
    body.cubicTo(cx - 320 * s, base - 420 * s, cx - 200 * s, base - 600 * s, cx - 110 * s, base - 640 * s)
    body.lineTo(cx + 110 * s, base - 640 * s)
    body.cubicTo(cx + 200 * s, base - 600 * s, cx + 320 * s, base - 420 * s, cx + 300 * s, base - 160 * s)
    body.close()
    c.drawPath(body, lin_paint((cx - 300 * s, 0), (cx + 300 * s, 0), [lo, wood, hi, wood, lo], [0, 0.25, 0.5, 0.75, 1]))
    for k in range(6):                                                                       # nếp áo
        x0 = cx - 220 * s + k * 88 * s
        c.drawLine(x0, base - 560 * s, x0 + (k - 2.5) * 14 * s, base - 180 * s, stroke(lo, 7 * s, 0.7))
    c.drawPath(oval(cx, base - 250 * s, 250 * s, 70 * s), fill(shade(wood, 0.08)))                  # đùi xếp bằng
    for sgn in (-1, 1):                                                                      # hai tay đặt gối
        c.drawPath(oval(cx + sgn * 150 * s, base - 300 * s, 62 * s, 44 * s), fill(hi))
    red = "#9a2a20" if not dark else "#5a1a16"
    c.drawPath(poly([(cx - 190 * s, base - 600 * s), (cx + 190 * s, base - 600 * s), (cx + 150 * s, base - 470 * s),
                     (cx, base - 420 * s), (cx - 150 * s, base - 470 * s)]), fill(red))           # khăn điều
    c.drawPath(rrect(cx - 46 * s, base - 690 * s, cx + 46 * s, base - 620 * s, 10 * s), fill(lo))    # cổ
    c.drawPath(oval(cx, base - 760 * s, 100 * s, 120 * s), lin_paint((cx - 100 * s, 0), (cx + 100 * s, 0), [lo, hi, wood]))
    for sgn in (-1, 1):                                                                      # tai dài
        c.drawPath(oval(cx + sgn * 104 * s, base - 760 * s, 20 * s, 52 * s), fill(wood))
    eye = "#1a120c"
    for sgn in (-1, 1):                                                                      # mắt khép hờ, lạnh
        c.drawLine(cx + sgn * 30 * s, base - 778 * s, cx + sgn * 68 * s, base - 772 * s, stroke(eye, 7 * s))
    c.drawLine(cx, base - 770 * s, cx, base - 730 * s, stroke(lo, 6 * s, 0.8))
    c.drawLine(cx - 30 * s, base - 704 * s, cx + 30 * s, base - 704 * s, stroke(eye, 6 * s))
    c.drawPath(poly([(cx - 130 * s, base - 850 * s), (cx + 130 * s, base - 850 * s), (cx + 60 * s, base - 1000 * s),
                     (cx, base - 1060 * s), (cx - 60 * s, base - 1000 * s)]), fill(lo))           # mũ núi
    c.drawRect(_R(cx - 140 * s, base - 870 * s, cx + 140 * s, base - 840 * s), fill(shade(lo, -0.2)))
    c.drawCircle(cx, base - 940 * s, 18 * s, fill("#c8a050" if not dark else "#6a5a3a"))
    rng = random.Random(5)
    for _ in range(10):                                                                      # nứt gỗ, sơn bong
        x = cx + rng.uniform(-240, 240) * s
        y = base - rng.uniform(200, 600) * s
        c.drawLine(x, y, x + rng.uniform(-20, 20) * s, y + rng.uniform(30, 80) * s, stroke(lo, 4 * s, 0.7))
    if lit:                               # ánh đèn hắt lên mép tượng (không phủ cả tượng)
        c.drawPath(oval(cx - 150 * s, base - 520 * s, 40 * s, 160 * s), fill("#ffb060", 0.12))


def _altar_table(c, cx, gy, w, h, red) -> None:
    c.drawRect(_R(cx - w / 2, gy - h, cx + w / 2, gy - h + 40), fill("#5a2a18"))
    c.drawPath(poly([(cx - w / 2 + 10, gy - h + 40), (cx + w / 2 - 10, gy - h + 40), (cx + w / 2 - 40, gy),
                     (cx - w / 2 + 40, gy)]), fill(red))                                      # khăn đỏ phủ
    for k in range(1, 9):
        x = cx - w / 2 + w * k / 9
        c.drawLine(x, gy - h + 40, x + (k - 4.5) * 4, gy, stroke(shade(red, -0.2), 5, 0.6))
    c.drawRect(_R(cx - w / 2 + 10, gy - h + 70, cx + w / 2 - 10, gy - h + 90), fill("#c8a050", 0.7))


def scene_mieu_than_nui_trong(tod: str) -> Scene:
    tod = _ti(tod)
    s = new_surface()
    c = s.getCanvas()
    floor = 1960
    lime = "#b8a888"
    c.drawRect(_R(0, 0, W, floor), fill(lime))
    rng = random.Random(51)
    for _ in range(40):
        c.drawPath(oval(rng.uniform(0, W), rng.uniform(100, floor - 100), rng.uniform(40, 160), rng.uniform(20, 70)),
                   fill("#6a5a3e" if rng.random() < 0.6 else "#5a6a46", 0.18))
    c.drawRect(_R(0, 0, W, 150), fill("#3a2a1e"))
    for x in (700, 3140):                                                                    # cột đỏ
        c.drawRect(_R(x - 60, 0, x + 60, floor), fill("#7a2a20"))
        c.drawRect(_R(x - 60, 0, x - 30, floor), fill("#8e3428"))
    for x in (980, 2860):                                                                    # phướn đỏ trơn
        c.drawPath(poly([(x - 110, 200), (x + 110, 200), (x + 110, 1100), (x, 1180), (x - 110, 1100)]), fill("#8a2a22"))
        c.drawRect(_R(x - 110, 200, x + 110, 240), fill("#c8a050"))
    # khám thờ + tượng
    c.drawRect(_R(1420, 260, 2420, 1300), fill("#2a1810"))
    c.drawRect(_R(1380, 220, 2460, 300), fill("#6a2a18"))
    c.drawRect(_R(1380, 220, 2460, 240), fill("#c8a050", 0.8))
    lit = tod != "dark"
    draw_mountain_god(c, 1920, 1300, 0.95, lit=lit, dark=tod == "dark")
    _altar_table(c, 1920, floor, 1500, 560, "#8a2018")
    top = floor - 560
    _incense(c, 1920, top, 1.8, lit)
    for x in (1350, 2490):                                                                   # đèn dầu hai bên
        c.drawPath(rrect(x - 40, top - 120, x + 40, top, 16), fill("#8ab0b8", 0.5))
        c.drawPath(oval(x, top - 10, 60, 16), fill("#6a5a3a"))
        if lit:
            c.drawPath(oval(x, top - 150, 16, 34), fill("#ffcf6a"))
            glow(c, x, top - 150, 260, "#ffb050", 0.6)
    for x in (1600, 2240):                                                                   # chén nước, đĩa
        c.drawPath(rrect(x - 30, top - 60, x + 30, top, 8), fill("#e8e4da"))
    # sàn gạch + chiếu, tấm chăn gấp ở góc
    c.drawRect(_R(0, floor, W, H), lin_paint((0, floor), (0, H), ["#7a5e44", "#3e2c20"]))
    for x in range(0, W, 180):
        c.drawLine(x, floor, x - 120, H, stroke("#5a4230", 4, 0.6))
    _mat(c, 2900, 3800, floor + 60, "#b89a62")
    c.drawPath(rrect(3080, floor - 60, 3560, floor + 40, 26), fill("#6a5a7a"))
    c.drawPath(rrect(3080, floor - 100, 3540, floor - 30, 26), fill("#7a6a8a"))
    c.drawLine(3100, floor - 66, 3530, floor - 66, stroke("#5a4a6a", 6))
    if tod == "day":
        c.drawPath(poly([(0, 300), (420, 300), (900, floor + 200), (0, floor + 200)]), fill("#fff2d0", 0.14))
    _dark(c, tod)
    if lit:
        glow(c, 1920, top + 60, 1100, "#ff9a4a", 0.18)
    _vignette(c, 0.55)
    slots = {"left": _slot(600, floor + 40, 1.0), "center": _slot(1150, floor + 60, 1.0),
             "right": _slot(2750, floor + 60, 1.0), "far_right": _slot(3300, floor + 40, 1.0),
             "blanket": _slot(3320, floor + 30, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=floor + 60)


# =================================================================== 6. village gate + ancient banyan
def _village_gate(c, cx, gy, s, tod) -> None:
    lime = {"day": "#d4c8a8", "dusk": "#9a8a8a", "night": "#3a4256", "fog": "#cbc4b2"}[tod]
    dark = shade(lime, -0.3)
    roof = {"day": "#5a5a4e", "dusk": "#3e3440", "night": "#161a28", "fog": "#7e7e74"}[tod]
    for sgn in (-1, 1):                                                                      # hai trụ
        x = cx + sgn * 380 * s
        c.drawRect(_R(x - 110 * s, gy - 900 * s, x + 110 * s, gy), fill(lime))
        c.drawRect(_R(x - 130 * s, gy - 940 * s, x + 130 * s, gy - 890 * s), fill(dark))
        c.drawPath(poly([(x - 90 * s, gy - 940 * s), (x + 90 * s, gy - 940 * s), (x, gy - 1050 * s)]), fill(roof))
        c.drawRect(_R(x - 70 * s, gy - 760 * s, x + 70 * s, gy - 200 * s), fill(shade(lime, -0.12)))
    arch = skia.Path()                                                                       # vòm cổng
    arch.moveTo(cx - 270 * s, gy)
    arch.lineTo(cx - 270 * s, gy - 520 * s)
    arch.quadTo(cx, gy - 760 * s, cx + 270 * s, gy - 520 * s)
    arch.lineTo(cx + 270 * s, gy)
    top = skia.Path()
    top.addRect(_R(cx - 300 * s, gy - 860 * s, cx + 300 * s, gy - 480 * s))
    c.drawPath(skia.Op(top, arch, skia.PathOp.kDifference_PathOp), fill(lime))
    c.drawRect(_R(cx - 200 * s, gy - 840 * s, cx + 200 * s, gy - 740 * s), fill(dark))        # biển trơn
    _curved_roof(c, cx, gy - 860 * s, 760 * s, 200 * s, roof)
    rng = random.Random(3)
    for _ in range(8):
        c.drawPath(oval(cx + rng.uniform(-480, 480) * s, gy - rng.uniform(50, 800) * s, rng.uniform(30, 70) * s,
                        rng.uniform(14, 30) * s), fill("#5a6a46", 0.22))


def scene_cong_lang_cay_da(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 1060
    _sky(c, tod, HZ)
    _mountains(c, tod, HZ, seed=61)
    _bamboo(c, 2700, HZ + 120, 700, FAR[tod], n=10, seed=62)
    _bamboo(c, 3600, HZ + 120, 760, FAR[tod], n=10, seed=63)
    gy = 1900
    c.drawRect(_R(0, HZ + 100, W, H), lin_paint((0, HZ + 100), (0, H), [shade(GROUND[tod], 0.05), shade(GROUND[tod], -0.32)]))
    road = {"day": "#b89a6e", "dusk": "#7a6064", "night": "#2c3244", "fog": "#b2a690"}[tod]
    c.drawPath(poly([(2650, HZ + 140), (2950, HZ + 140), (3600, H), (1900, H)]), fill(road, 0.85))
    _banyan(c, 900, gy, 1.25, FAR[tod] if tod != "day" else "#3a5634", seed=64)
    c.drawRect(_R(560, gy - 120, 1240, gy), fill(STONE[tod]))                                  # bệ đá gốc đa
    c.drawRect(_R(560, gy - 130, 1240, gy - 110), fill(shade(STONE[tod], 0.2)))
    _incense(c, 900, gy - 120, 1.2, tod in ("night", "dusk"))
    _village_gate(c, 2800, gy - 60, 0.95, tod)
    _grass(c, 0, W, gy - 30, H, 140, 65, GRASS[tod])
    _veils(c, tod, 1250)
    _vignette(c, 0.4)
    slots = {"far_left": _slot(380, 2030, 1.0), "left": _slot(1450, 2040, 1.0), "center": _slot(2050, 2050, 1.0),
             "gate": _slot(2800, 1960, 0.95), "right": _slot(3400, 2050, 1.0), "far_right": _slot(3650, 2040, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=2050)


# =================================================================== 7. boulder clearing in the forest
def scene_bai_da_rung(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    canopy = {"day": "#2e4a30", "dusk": "#241e2c", "night": "#070b14", "fog": "#7a8072"}[tod]
    trunk = {"day": "#4a3a2a", "dusk": "#2e2430", "night": "#0e121c", "fog": "#6e6a5e"}[tod]
    c.drawRect(_R(0, 0, W, H), lin_paint((0, 0), (0, 1500), [shade(canopy, -0.2), shade(canopy, 0.25)]))
    rng = random.Random(71)
    for _ in range(26):                                                                      # thân cây xa
        x = rng.uniform(0, W)
        w = rng.uniform(40, 110)
        c.drawRect(_R(x - w / 2, 0, x + w / 2, 1500), fill(shade(trunk, 0.15), 0.6))
    for x, w in ((180, 260), (3600, 300), (1300, 150), (2700, 170)):                          # thân cây gần
        c.drawRect(_R(x - w / 2, 0, x + w / 2, 1700), fill(trunk))
        c.drawRect(_R(x - w / 2, 0, x - w / 2 + w * 0.2, 1700), fill(shade(trunk, 0.15)))
    for _ in range(40):                                                                      # tán lá trên
        c.drawCircle(rng.uniform(-100, W + 100), rng.uniform(-100, 380), rng.uniform(160, 320), fill(shade(canopy, -0.12)))
    if tod in ("day", "fog"):
        for x in (1500, 2300, 2900):                                                         # tia nắng
            c.drawPath(poly([(x - 60, 0), (x + 60, 0), (x + 420, 1700), (x + 180, 1700)]), fill("#fff6d8", 0.12))
    elif tod == "night":
        c.drawPath(poly([(2100, 0), (2200, 0), (2500, 1700), (2300, 1700)]), fill("#bcd0ff", 0.08))
    gy = 1720
    ground = {"day": "#5a5236", "dusk": "#3a3036", "night": "#121826", "fog": "#7e7a6a"}[tod]
    c.drawRect(_R(0, gy - 120, W, H), lin_paint((0, gy - 120), (0, H), [ground, shade(ground, -0.35)]))
    st = STONE[tod]
    for x, y, w, h, sd in ((500, gy + 40, 700, 520, 1), (3300, gy + 60, 820, 600, 2), (1150, gy - 20, 420, 300, 3),
                           (2650, gy - 30, 480, 330, 4), (220, gy + 300, 500, 300, 5), (3700, gy + 320, 420, 260, 6)):
        _rock(c, x, y, w, h, st, seed=sd, moss=True)
    # phiến đá phẳng giữa bãi (như bệ thờ tự nhiên)
    c.drawPath(poly([(1500, gy + 90), (2350, gy + 90), (2420, gy + 160), (1440, gy + 160)]), fill(shade(st, -0.1)))
    c.drawPath(poly([(1520, gy + 60), (2330, gy + 60), (2350, gy + 90), (1500, gy + 90)]), fill(shade(st, 0.14)))
    for x, sc in ((900, 240), (2900, 260), (1900, 200), (100, 280), (3800, 260)):
        _fern(c, x, gy + 380, sc, GRASS[tod], seed=x)
    _grass(c, 0, W, gy, H, 120, 72, GRASS[tod])
    if tod == "fog":
        _mist(c, gy - 100, 260, 0.45, seed=73, n=12)
    elif tod == "night":
        c.drawRect(_R(0, 0, W, H), fill("#060a14", 0.3))
    _vignette(c, 0.55)
    slots = {"left": _slot(1050, 2000, 1.0), "center": _slot(1920, 2010, 1.0), "right": _slot(2780, 2000, 1.0),
             "far_left": _slot(700, 1990, 0.97), "far_right": _slot(3100, 1990, 0.97),
             "slab": _slot(1920, gy + 80, 0.95)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=2010)


# =================================================================== 8. small-town guesthouse room
def scene_phong_nha_nghi(tod: str) -> Scene:
    tod = _ti(tod)
    s = new_surface()
    c = s.getCanvas()
    floor = 1960
    wall = "#c9c2a6"
    c.drawRect(_R(0, 0, W, floor), fill(wall))
    c.drawRect(_R(0, 0, W, 60), fill(shade(wall, -0.1)))
    c.drawRect(_R(0, floor, W, H), fill("#b8b0a0"))
    for x in range(0, W, 240):                                                               # sàn gạch hoa
        c.drawLine(x, floor, x - 160, H, stroke("#9a9282", 4))
    for y in (floor + 70, floor + 160):
        c.drawLine(0, y, W, y, stroke("#9a9282", 4))
    c.drawRect(_R(0, floor - 30, W, floor), fill(shade(wall, -0.25)))                           # chân tường
    # cửa ra vào
    c.drawRect(_R(200, 620, 720, floor), fill("#7a5a3a"))
    c.drawRect(_R(240, 660, 680, floor - 40), fill("#8a6a48"))
    c.drawCircle(640, 1300, 18, fill("#d8c070"))
    # cửa sổ rèm
    sky = {"day": "#d8e6ea", "night": "#121a30", "dark": "#0a0f1c"}[tod]
    c.drawRect(_R(1050, 520, 1850, 1180), fill(sky))
    for x in (1050, 1450):
        c.drawLine(x + 400, 520, x + 400, 1180, stroke("#ece8dc", 14))
    c.drawPath(poly([(980, 480), (1240, 480), (1180, 1240), (960, 1240)]), fill("#9a5a5a"))
    c.drawPath(poly([(1660, 480), (1920, 480), (1940, 1240), (1720, 1240)]), fill("#9a5a5a"))
    c.drawRect(_R(960, 460, 1940, 490), fill("#6a4a3a"))
    # điều hoà
    c.drawPath(rrect(2300, 300, 3000, 520, 24), fill("#eeeeea"))
    for k in range(4):
        c.drawLine(2340, 440 + k * 18, 2960, 440 + k * 18, stroke("#c8c8c4", 4))
    c.drawCircle(2930, 340, 8, fill("#3ad06a" if tod != "dark" else "#1a6a3a"))
    # giường đôi (đầu giường bên phải), gối, chăn trắng
    bed_l, bed_r = 2150, 3700
    c.drawRect(_R(bed_r - 40, 980, bed_r + 60, floor), fill("#6a4428"))                       # đầu giường
    c.drawRect(_R(bed_l, 1560, bed_r, 1700), fill("#f2f0ea"))                                  # nệm
    c.drawRect(_R(bed_l, 1700, bed_r, 1760), fill("#7a5032"))
    for x in (bed_l + 30, bed_r - 60):
        c.drawRect(_R(x, 1760, x + 30, floor), fill("#6a4428"))
    c.drawPath(rrect(bed_r - 520, 1460, bed_r - 60, 1580, 40), fill("#ffffff"))                # gối
    c.drawPath(poly([(bed_l - 20, 1600), (bed_r - 560, 1580), (bed_r - 560, 1720), (bed_l - 30, 1740)]), fill("#e4e8f0"))
    # tủ + TV
    c.drawRect(_R(1050, 1520, 1850, floor), fill("#7a5032"))
    c.drawRect(_R(1080, 1560, 1440, floor - 40), fill("#8a6040"))
    c.drawRect(_R(1460, 1560, 1820, floor - 40), fill("#8a6040"))
    c.drawPath(rrect(1150, 1180, 1750, 1500, 14), fill("#16161a"))
    c.drawRect(_R(1180, 1210, 1720, 1470), fill("#2a3a5a" if tod != "day" else "#1e2226"))
    c.drawRect(_R(1400, 1500, 1500, 1520), fill("#16161a"))
    # gương
    c.drawPath(rrect(3820 - 30, 700, 3840, 1300, 10), fill("#a8b8c0"))
    # đèn ngủ
    c.drawRect(_R(1900, 1650, 2080, floor), fill("#6a4428"))
    c.drawPath(poly([(1930, 1450), (2050, 1450), (2080, 1580), (1900, 1580)]), fill("#f0e0b0"))
    c.drawRect(_R(1982, 1580, 1998, 1650), fill("#4a3020"))
    if tod != "day":
        glow(c, 1990, 1520, 500, "#ffd890", 0.5 if tod == "night" else 0.3)
    _dark(c, tod)
    _vignette(c, 0.45)
    slots = {"left": _slot(860, floor + 20, 1.0), "center": _slot(1500, floor + 40, 1.0),
             "right": _slot(2050, floor + 30, 1.0), "bed": _slot(2700, 1600, 1.0, pose="sit"),
             "far_left": _slot(460, floor + 20, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=floor + 30)


# =================================================================== 9. hillside cemetery
def scene_nghia_trang_suon_nui(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 860
    _sky(c, tod, HZ)
    _mountains(c, tod, HZ, seed=81, amp=420)
    slope = skia.Path()                                                                      # sườn dốc lên phải
    slope.moveTo(0, 1500)
    slope.cubicTo(1400, 1400, 2600, 1000, W, 820)
    slope.lineTo(W, H)
    slope.lineTo(0, H)
    slope.close()
    c.drawPath(slope, lin_paint((0, 820), (0, H), [shade(GROUND[tod], 0.08), shade(GROUND[tod], -0.32)]))
    lit = tod in ("night", "dusk")
    rng = random.Random(82)
    # các bậc mộ theo sườn (xa -> gần)
    for x, base, sc in ((3500, 980, 0.38), (3150, 1040, 0.4), (2800, 1120, 0.42), (2450, 1200, 0.46), (3600, 1180, 0.48),
                        (2100, 1290, 0.5), (3250, 1300, 0.55), (1700, 1390, 0.55), (2800, 1400, 0.6), (3700, 1460, 0.66)):
        c.drawLine(x - 260 * sc, base + 6, x + 260 * sc, base + 6, stroke(shade(STONE[tod], -0.2), 10 * sc + 4, 0.7))
        _grave(c, x, base, sc, tod, seed=int(x + base), kind="earth" if rng.random() < 0.35 else "tiled",
               lit=lit and rng.random() < 0.5)
    _pines(c, 2200, W, 900, 380, PINE[tod], 8, 83)
    _pine(c, 420, 1700, 980, shade(PINE[tod], -0.05))
    _grave(c, 3300, 2040, 1.15, tod, seed=84, lit=lit)
    _grass(c, 0, W, 1400, H, 200, 85, GRASS[tod])
    _veils(c, tod, 1250)
    _vignette(c, 0.45)
    slots = {"far_left": _slot(700, 1940, 1.0), "left": _slot(1250, 1950, 1.0), "center": _slot(1850, 1940, 1.0),
             "right": _slot(2500, 1930, 1.0), "far_right": _slot(2950, 1900, 0.96), "uphill": _slot(2300, 1380, 0.55)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=1950)


# =================================================================== 10. coach stopped on a mountain pass road
def _coach(c, l, gy, L, tod) -> None:
    """Xe khách 29 chỗ nhìn ngang (đầu xe bên phải), không chữ: thân trắng sọc, kính đen, cửa lên xuống mở."""
    H_ = L * 0.3
    body = {"day": "#eeeae0", "dusk": "#b8a8a8", "night": "#4a5066", "fog": "#d8d6cc"}[tod]
    stripe = {"day": "#2f6aa8", "dusk": "#3a4e78", "night": "#1e2a44", "fog": "#6a86a8"}[tod]
    glass = {"day": "#2a3644", "dusk": "#2a2836", "night": "#ffd88a", "fog": "#4a545e"}[tod]
    top = gy - H_ - L * 0.06
    c.drawPath(oval(l + L / 2, gy + 6, L * 0.52, 22), fill("#000000", 0.3))
    c.drawPath(rrect(l, top, l + L, gy - L * 0.06, L * 0.03), fill(body))
    c.drawRect(_R(l, top + H_ * 0.62, l + L, top + H_ * 0.7), fill(stripe))
    c.drawRect(_R(l, top + H_ * 0.74, l + L, top + H_ * 0.77), fill(stripe))
    for k in range(7):                                                                       # cửa sổ hành khách
        x0 = l + L * 0.04 + k * L * 0.112
        c.drawPath(rrect(x0, top + H_ * 0.14, x0 + L * 0.1, top + H_ * 0.5, 10), fill(glass))
    c.drawPath(rrect(l + L * 0.84, top + H_ * 0.1, l + L * 0.985, top + H_ * 0.56, 14), fill(glass))  # kính lái
    c.drawRect(_R(l + L * 0.8, top + H_ * 0.12, l + L * 0.835, gy - L * 0.07), fill("#1a1a1e"))  # cửa mở
    if tod == "night":
        glow(c, l + L * 0.5, top + H_ * 0.32, L * 0.4, "#ffc870", 0.35)
        glow(c, l + L, gy - L * 0.1, L * 0.18, "#fff0c0", 0.6)
    for x in (l + L * 0.17, l + L * 0.76):                                                   # bánh xe
        c.drawCircle(x, gy - L * 0.045, L * 0.05, fill("#18181c"))
        c.drawCircle(x, gy - L * 0.045, L * 0.027, fill("#8a9098"))
    c.drawPath(rrect(l + L * 0.97, gy - L * 0.12, l + L * 1.005, gy - L * 0.09, 6), fill("#f4f0d8"))


def scene_xe_khach_duong_nui(tod: str) -> Scene:
    tod = _t(tod)
    s = new_surface()
    c = s.getCanvas()
    HZ = 1000
    _sky(c, tod, HZ)
    _mountains(c, tod, HZ, seed=91, amp=560)
    _pines(c, 0, W, 1180, 320, PINE[tod], 14, 92)
    c.drawRect(_R(0, 1240, W, 1560), fill(shade(RIDGE[tod][3], 0.04)))
    road = {"day": "#6a6a6e", "dusk": "#4a4250", "night": "#20242e", "fog": "#9a9a98"}[tod]
    c.drawRect(_R(0, 1560, W, 1900), lin_paint((0, 1560), (0, 1900), [shade(road, 0.08), shade(road, -0.1)]))
    for x in range(0, W, 360):
        c.drawRect(_R(x, 1722, x + 200, 1736), fill("#e8e4d0", 0.7))
    rail = {"day": "#c8ccd0", "dusk": "#8a8090", "night": "#3e4456", "fog": "#c4c4c0"}[tod]
    c.drawRect(_R(0, 1520, W, 1550), fill(rail))                                              # hộ lan
    for x in range(40, W, 300):
        c.drawRect(_R(x, 1520, x + 18, 1590), fill(shade(rail, -0.2)))
    _coach(c, 1150, 1720, 2600, tod)
    c.drawRect(_R(0, 1900, W, H), lin_paint((0, 1900), (0, H), [GROUND[tod], shade(GROUND[tod], -0.3)]))  # lề đất
    _grass(c, 0, W, 1910, H, 100, 93, GRASS[tod])
    _post(c, 520, 2040, 500, WOOD[tod])
    _veils(c, tod, 1200)
    _vignette(c, 0.38)
    slots = {"far_left": _slot(800, 2050, 1.0), "left": _slot(1250, 2060, 1.0), "center": _slot(1900, 2060, 1.0),
             "door": _slot(3260, 2050, 1.0), "right": _slot(2700, 2060, 1.0), "far_right": _slot(3650, 2050, 1.0)}
    return Scene(None, s.makeImageSnapshot(), slots=slots, floor_y=2060)


# =================================================================== registration
LIBRARY_SCENES = {
    "lang_mien_nui": scene_lang_mien_nui,
    "duong_nui_vao_lang": scene_duong_nui_vao_lang,
    "nha_go_mien_nui": scene_nha_go_mien_nui,
    "nha_go_mien_nui_trong": scene_nha_go_mien_nui_trong,
    "nha_truong_thon": scene_nha_truong_thon,
    "nha_ong_ba": scene_nha_ong_ba,
    "mieu_than_nui": scene_mieu_than_nui,
    "mieu_than_nui_trong": scene_mieu_than_nui_trong,
    "cong_lang_cay_da": scene_cong_lang_cay_da,
    "bai_da_rung": scene_bai_da_rung,
    "phong_nha_nghi": scene_phong_nha_nghi,
    "nghia_trang_suon_nui": scene_nghia_trang_suon_nui,
    "xe_khach_duong_nui": scene_xe_khach_duong_nui,
}

LIBRARY_TAGS = {
    "lang_mien_nui": ["làng miền núi", "bản làng", "làng", "núi", "ruộng bậc thang", "nhà gỗ", "khói bếp", "toàn cảnh",
                      "mountain village", "highland village", "terraced fields", "panorama", "wooden houses"],
    "duong_nui_vao_lang": ["đường núi", "đường đất", "đường vào làng", "vách núi", "đèo", "rừng thông", "cột mốc",
                           "mountain road", "dirt road", "road to the village", "cliff", "pine trees"],
    "nha_go_mien_nui": ["nhà gỗ", "nhà miền núi", "nhà sàn", "sân nhà", "hiên nhà", "củi", "chum nước", "nhà quê",
                        "wooden house", "mountain house", "village house", "porch", "yard", "firewood"],
    "nha_go_mien_nui_trong": ["trong nhà", "nhà gỗ", "bếp củi", "bếp lửa", "bàn thờ", "chiếu", "mâm cơm", "nhà quê",
                              "inside wooden house", "fire hearth", "ancestor altar", "mat", "low table"],
    "nha_truong_thon": ["nhà trưởng thôn", "trưởng bản", "tủ thờ", "bàn trà", "đồng hồ treo", "bằng khen", "phòng khách quê",
                        "village head house", "altar cabinet", "tea table", "rural living room"],
    "nha_ong_ba": ["nhà nghèo", "túp lều", "vách tre", "mái tranh", "bếp củi", "chõng tre", "ông già", "gậy chống",
                   "poor hut", "bamboo walls", "thatched roof", "old man home", "hearth"],
    "mieu_than_nui": ["miếu", "miếu thần núi", "đền", "miếu cổ", "bậc đá", "cây đa", "bát hương", "linh thiêng",
                      "mountain shrine", "old shrine", "village shrine", "stone steps", "banyan"],
    "mieu_than_nui_trong": ["trong miếu", "bàn thờ", "tượng thần", "tượng gỗ", "thần núi", "bát hương", "đèn dầu",
                            "phướn đỏ", "tấm chăn", "inside shrine", "altar", "wooden statue", "mountain god",
                            "incense bowl", "oil lamps", "blanket"],
    "cong_lang_cay_da": ["cổng làng", "cây đa", "cây đa cổ thụ", "gốc đa", "đầu làng", "village gate", "banyan tree",
                         "ancient banyan", "village entrance"],
    "bai_da_rung": ["bãi đá", "rừng", "rừng sâu", "tảng đá", "phiến đá", "dương xỉ", "boulders", "forest clearing",
                    "deep forest", "stone slab", "ferns"],
    "phong_nha_nghi": ["nhà nghỉ", "phòng nhà nghỉ", "khách sạn nhỏ", "phòng trọ", "thị trấn", "giường đôi", "tivi",
                       "điều hoà", "guesthouse room", "motel room", "small hotel", "double bed"],
    "nghia_trang_suon_nui": ["nghĩa trang", "nghĩa địa", "sườn núi", "mộ", "bia mộ", "rừng thông", "hillside cemetery",
                             "mountain graveyard", "graves on slope", "pines"],
    "xe_khach_duong_nui": ["xe khách", "xe khách dừng", "đường đèo", "đường núi", "xuống xe", "về làng", "lên thị trấn",
                           "coach bus", "bus stop", "mountain pass road", "guardrail", "get off the bus"],
}

TOD_VI: dict[str, str] = {}
TOD_EN: dict[str, str] = {}
TOD_SCHEMA: dict[str, str] = {}
TOD_FLOW: dict[str, str] = {}
