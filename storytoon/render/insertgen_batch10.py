"""Batch-10 inserts (provenance 'procedural_library'): everyday Vietnamese meal seen straight from above.

  rice_bowl_top   one bowl of rice with chopsticks resting on the rim, on a wooden table
  meal_tray_top   family meal tray: rice bowls, greens, braised fish, soup, fish-sauce dish, rice pot, on a mat

No baked text. Pure ASCII source. Loaded by insertgen like batches 2-9.
"""
from __future__ import annotations

import math
import random

import skia

from .insertgen_batch2 import LH, LW, _begin, _blurred, _vignette, _wood_top
from .skutil import color, fill, oval, rrect, shade, stroke


def _R(l, t, r, b) -> skia.Rect:
    return skia.Rect.MakeLTRB(l, t, r, b)


# =================================================================== top-down pieces
def _rice(c, cx, cy, r, seed=1) -> None:
    """Rice surface seen from above: soft white dome + scattered grains."""
    c.drawCircle(cx, cy, r, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
        skia.Point(cx - r * 0.25, cy - r * 0.25), r * 1.3, [color("#ffffff"), color("#ece6d6")], None)))
    rng = random.Random(seed)
    for _ in range(int(r * 1.2)):
        a = rng.uniform(0, math.tau)
        d = r * math.sqrt(rng.random()) * 0.95
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        c.save()
        c.rotate(rng.uniform(0, 180), x, y)
        c.drawPath(oval(x, y, r * 0.035, r * 0.014), fill(rng.choice(["#ffffff", "#e8e2d2", "#f6f2e8"])))
        c.restore()


def bowl_top(c, cx, cy, r, inner=None, seed=1, rim="#f2efe8", pattern="#3a6aa8") -> None:
    """Round bowl from above: shadow, rim ring with a blue band, food inside (callback or rice)."""
    c.drawCircle(cx + r * 0.06, cy + r * 0.1, r * 1.02, _blurred("#000000", 0.35, r * 0.08))
    c.drawCircle(cx, cy, r, fill(rim))
    c.drawCircle(cx, cy, r * 0.9, stroke(pattern, r * 0.05))
    for k in range(12):
        a = k * math.tau / 12
        c.drawCircle(cx + math.cos(a) * r * 0.9, cy + math.sin(a) * r * 0.9, r * 0.03, fill(rim))
    c.drawCircle(cx, cy, r * 0.82, fill(shade(rim, -0.12)))
    if inner is None:
        _rice(c, cx, cy, r * 0.8, seed)
    else:
        inner(c, cx, cy, r * 0.8)


def chopsticks(c, x0, y0, x1, y1, w, col="#b07a40") -> None:
    for d in (-w * 1.2, w * 1.2):
        nx, ny = -(y1 - y0), (x1 - x0)
        n = math.hypot(nx, ny) or 1
        ox, oy = nx / n * d, ny / n * d
        c.drawLine(x0 + ox + w * 0.6, y0 + oy + w * 0.6, x1 + ox + w * 0.6, y1 + oy + w * 0.6,
                   stroke("#000000", w, 0.25))
        c.drawLine(x0 + ox, y0 + oy, x1 + ox, y1 + oy, stroke(col, w))
        c.drawLine(x0 + ox, y0 + oy, x0 + ox + (x1 - x0) * 0.25, y0 + oy + (y1 - y0) * 0.25,
                   stroke(shade(col, -0.25), w))


def _greens(c, cx, cy, r) -> None:
    rng = random.Random(4)
    for _ in range(46):
        a = rng.uniform(0, math.tau)
        d = r * math.sqrt(rng.random()) * 0.85
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        c.save()
        c.rotate(rng.uniform(0, 180), x, y)
        c.drawPath(oval(x, y, r * 0.2, r * 0.055), fill(rng.choice(["#3f7a32", "#5a9a3e", "#4a8a38"])))
        c.restore()
    for _ in range(10):
        x, y = cx + rng.uniform(-r * 0.6, r * 0.6), cy + rng.uniform(-r * 0.6, r * 0.6)
        c.drawCircle(x, y, r * 0.04, fill("#f2e6c8"))          # garlic


def _fish(c, cx, cy, r) -> None:
    c.drawCircle(cx, cy, r * 0.95, fill("#8a4a1e", 0.85))       # braising sauce
    for k, (dx, dy) in enumerate(((-0.35, -0.2), (0.25, 0.1), (-0.05, 0.4))):
        c.drawPath(rrect(cx + (dx - 0.22) * r, cy + (dy - 0.16) * r, cx + (dx + 0.22) * r, cy + (dy + 0.16) * r,
                         r * 0.1), fill("#b8662a"))
        c.drawLine(cx + (dx - 0.15) * r, cy + dy * r, cx + (dx + 0.15) * r, cy + dy * r, stroke("#8a3e14", r * 0.03))
    rng = random.Random(5)
    for _ in range(8):
        c.drawCircle(cx + rng.uniform(-r * 0.6, r * 0.6), cy + rng.uniform(-r * 0.6, r * 0.6), r * 0.03,
                     fill("#d8352a"))                            # chili


def _soup(c, cx, cy, r) -> None:
    c.drawCircle(cx, cy, r, fill("#d8b868", 0.9))
    rng = random.Random(7)
    for _ in range(16):
        x, y = cx + rng.uniform(-r * 0.7, r * 0.7), cy + rng.uniform(-r * 0.7, r * 0.7)
        c.drawPath(oval(x, y, r * 0.12, r * 0.05), fill("#4a8a38"))
    for _ in range(5):
        x, y = cx + rng.uniform(-r * 0.5, r * 0.5), cy + rng.uniform(-r * 0.5, r * 0.5)
        c.drawCircle(x, y, r * 0.1, fill("#e8a040"))            # tomato / pumpkin
    c.drawPath(oval(cx - r * 0.3, cy - r * 0.35, r * 0.25, r * 0.08), fill("#ffffff", 0.35))


def _fish_sauce(c, cx, cy, r) -> None:
    c.drawCircle(cx, cy, r, fill("#b8762a", 0.95))
    for dx, dy in ((-0.2, -0.1), (0.15, 0.2), (0.25, -0.25)):
        c.drawCircle(cx + dx * r, cy + dy * r, r * 0.1, fill("#e8352a"))
    c.drawCircle(cx - 0.1 * r, cy + 0.25 * r, r * 0.08, fill("#f2e6c8"))


def plate_top(c, cx, cy, r, inner) -> None:
    c.drawCircle(cx + r * 0.05, cy + r * 0.08, r * 1.02, _blurred("#000000", 0.3, r * 0.06))
    c.drawCircle(cx, cy, r, fill("#f4f2ec"))
    c.drawCircle(cx, cy, r * 0.78, fill("#e8e4da"))
    inner(c, cx, cy, r * 0.74)


# =================================================================== inserts
def ins_rice_bowl_top(p, size):
    s, c = _begin(size)
    _wood_top(c, p.get("desk", "#9a6a42"))
    cx, cy, r = LW * 0.5, LH * 0.52, LH * 0.34
    bowl_top(c, cx, cy, r, seed=3)
    chopsticks(c, cx - r * 1.35, cy - r * 0.95, cx + r * 1.25, cy - r * 0.1, r * 0.035)
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


def _mat(c) -> None:
    """Bamboo / sedge mat (chieu) seen from above."""
    c.drawRect(_R(0, 0, LW, LH), fill("#d8c08a"))
    for y in range(0, int(LH), 26):
        c.drawLine(0, y, LW, y, stroke("#c4a86c", 6, 0.7))
    for x in range(0, int(LW), 180):
        c.drawLine(x, 0, x, LH, stroke("#b8985a", 3, 0.4))
    for x in (260, LW - 260):
        c.drawRect(_R(x - 30, 0, x + 30, LH), fill("#a8343a", 0.75))


def ins_meal_tray_top(p, size):
    s, c = _begin(size)
    _mat(c)
    cx, cy, R = LW * 0.5, LH * 0.5, LH * 0.47
    c.drawCircle(cx + 20, cy + 30, R * 1.01, _blurred("#000000", 0.35, 40))
    c.drawCircle(cx, cy, R, fill("#c8ccd2"))                                    # aluminium tray
    c.drawCircle(cx, cy, R * 0.94, fill("#b4b9c0"))
    c.drawCircle(cx, cy, R * 0.94, stroke("#d8dce0", 8))
    plate_top(c, cx - R * 0.32, cy - R * 0.3, R * 0.27, _greens)               # greens
    plate_top(c, cx + R * 0.3, cy - R * 0.32, R * 0.26, _fish)                 # braised fish
    bowl_top(c, cx, cy + R * 0.02, R * 0.22, inner=_soup, rim="#ece6d8")       # soup
    bowl_top(c, cx + R * 0.06, cy - R * 0.62, R * 0.1, inner=_fish_sauce)      # fish sauce
    for k, (dx, dy) in enumerate(((-0.55, 0.32), (-0.18, 0.62), (0.22, 0.62), (0.56, 0.3))):
        bx, by = cx + dx * R, cy + dy * R
        bowl_top(c, bx, by, R * 0.15, seed=10 + k)
        chopsticks(c, bx - R * 0.2, by + R * 0.2, bx + R * 0.12, by - R * 0.18, R * 0.012)
    # rice pot beside the tray
    px, py, pr = cx + R * 1.22, cy + R * 0.35, R * 0.28
    c.drawCircle(px + 14, py + 20, pr * 1.04, _blurred("#000000", 0.35, 30))
    c.drawCircle(px, py, pr, fill("#9aa0a8"))
    c.drawCircle(px, py, pr * 0.9, fill("#c8ccd2"))
    c.drawPath(rrect(px - pr * 0.14, py - pr * 0.08, px + pr * 0.14, py + pr * 0.08, pr * 0.05), fill("#2a2a2e"))
    for sx in (-1, 1):
        c.drawPath(rrect(px + sx * pr * 0.95 - pr * 0.12, py - pr * 0.08, px + sx * pr * 0.95 + pr * 0.12,
                         py + pr * 0.08, pr * 0.05), fill("#2a2a2e"))
    _vignette(c, 0.4)
    return s.makeImageSnapshot()


INSERTS = {"rice_bowl_top": ins_rice_bowl_top, "meal_tray_top": ins_meal_tray_top}
TAGS = {
    "rice_bowl_top": ["bat com", "rice bowl", "top view", "chopsticks", "meal", "eating"],
    "meal_tray_top": ["mam com", "family meal", "meal tray", "top view", "dinner", "rice", "soup", "fish", "greens"],
}
PROPS = {
    "rice_bowl_top": ["rice_bowl", "bowl", "chopsticks"],
    "meal_tray_top": ["meal_tray", "family_meal", "dinner_tray"],
}
SCREENS: dict = {}
