"""Batch-8 inserts -- the house-sitter story (provenance 'procedural_library').

House rules note on the fridge (+ red rule 4 / + stick), child's crayon drawing (held / slid under a door), framed
photo of grandma and girl, padlocked door 3 with a duck sticker, keys dropped in a palm, wallet + cracked phone on a
newspaper, generic ID card, phone screens (video gallery on a cracked screen, search results, bank balance 777.00,
job post 'house sitter wanted'), breaking-news TV frame, pay-per-night cards, attic floor with an instant camera and
photos, wet pale hand on a door knob, wet footprints on stepping stones, myna in its cage, and CHAIR close-ups (empty
chair in the dark, empty rocking chair, red street stool).

ALL baked text is ENGLISH and generic (people are initials). Pure ASCII source. Loaded by insertgen like batches 2-7.
"""
from __future__ import annotations

import math
import random

import skia

from . import seats
from .insertgen import _lin, _rad, _shadow, _status_bar, text
from .insertgen_batch2 import LH, LW, _begin, _blurred, _vignette, _wood_top
from .skutil import fill, oval, poly, rrect, shade, stroke

INK = "#25407a"
RED = "#c8352e"


def _R(l, t, r, b) -> skia.Rect:
    return skia.Rect.MakeLTRB(l, t, r, b)


def _with(fn, **defaults):
    def run(p, size):
        q = dict(defaults)
        q.update(p or {})
        return fn(q, size)
    run.__doc__ = fn.__doc__
    return run


def _bokeh_bg(c, base="#a89a84", seed=1) -> None:
    c.drawRect(_R(0, 0, LW, LH), _lin((0, 0), (0, LH), [shade(base, 0.08), base, shade(base, -0.2)]))
    rng = random.Random(seed)
    for _ in range(9):
        x, y = rng.uniform(0, LW), rng.uniform(0, LH)
        w, h = rng.uniform(300, 800), rng.uniform(400, 1200)
        c.drawRect(_R(x, y, x + w, y + h), _blurred(shade(base, rng.uniform(-0.3, 0.1)), 0.6, 60))


def _crack(c, cx, cy, r, w=4.0, seed=3, a=0.8) -> None:
    rng = random.Random(seed)
    for k in range(8):
        ang = math.radians(k * 45 + rng.uniform(-15, 15))
        x, y = cx, cy
        p = skia.Path()
        p.moveTo(x, y)
        for _ in range(4):
            x += math.cos(ang) * r / 4 + rng.uniform(-30, 30)
            y += math.sin(ang) * r / 4 + rng.uniform(-30, 30)
            p.lineTo(x, y)
        c.drawPath(p, stroke("#e8eef4", w, a))
    for f in (0.12, 0.22):
        c.drawCircle(cx, cy, r * f, stroke("#e8eef4", w * 0.6, a * 0.7))


# =================================================================== rules note on the fridge
RULES = ["Please look after the house", "1. Keep the porch light on all night.", "2. At 3 AM, if someone knocks,",
         "    do not open, no matter whose voice.", "3. Never open room 3."]


def ins_fridge_rules_note(p, size):
    """Ruled note held by a red magnet on a grey fridge door; params: rule4 (red), stick (wooden stick writing)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), _lin((0, 0), (LW, LH), ["#8a8c90", "#6a6c70", "#4e5054"]))
    c.drawRect(_R(LW - 260, 0, LW - 200, LH), fill("#a8aab0"))
    for (x, y, col) in ((440, 300, "#d8a030"), (3060, 420, "#3a9a4a"), (540, 1420, "#c8404a"), (460, 1560, "#b8407a")):
        c.drawCircle(x, y, 70, fill(col))
    c.drawRect(_R(160, 1560, 720, 1940), _blurred("#e8e4dc", 0.7, 10))
    l, t, r, b = 1250.0, 100.0, 2560.0, 1240.0
    c.save()
    c.rotate(-1.2, (l + r) / 2, (t + b) / 2)
    _shadow(c, rrect(l, t, r, b, 4), 30, 20, 0.5)
    c.drawRect(_R(l, t, r, b), fill("#f4eee0"))
    for k in range(1, 12):
        c.drawLine(l, t + 100 + k * 92, r, t + 100 + k * 92, stroke("#a8b8d8", 3))
    c.drawLine(l + 130, t, l + 130, b, stroke("#e08a8a", 3))
    for i, ln in enumerate(p.get("rules") or RULES):
        text(c, ln, l + 170, t + 250 + i * 128, 64 if i else 70, INK, "semibold", max_w=r - l - 220)
    if p.get("rule4"):
        text(c, p.get("rule4_text", "4. Sis..."), l + 180, t + 250 + 5 * 128 + 40, 76, RED, "bold")
    text(c, p.get("signature", "- P."), r - 180, b - 100, 64, INK, "semibold", "right")
    c.restore()
    c.drawCircle(1880, 140, 100, _rad(1850, 110, 110, ["#f07060", "#c8352e", "#8a1e18"]))
    c.drawRect(_R(2860, 1060, 3360, 1880), fill("#d8d4cc"))
    c.drawRect(_R(2860, 1060, 3360, 1200), fill(RED))
    text(c, p.get("calendar", "CALENDAR"), 3110, 1150, 60, "#ffffff", "bold", "center")
    for rr in range(4):
        for k in range(5):
            c.drawRect(_R(2900 + k * 90, 1250 + rr * 150, 2960 + k * 90, 1330 + rr * 150), fill("#a8a6a0"))
    c.drawCircle(3070, 1060, 30, fill("#3a5ab0"))
    if p.get("stick"):
        c.drawLine(3200, 90, 2470, 700, stroke("#f2e8d8", 40))
        c.drawCircle(2475, 700, 22, fill("#d8a040"))
        c.drawArc(_R(2410, 700, 2470, 860), 80, 120, False, stroke(RED, 12))
    _vignette(c, 0.5)
    return s.makeImageSnapshot()


# =================================================================== child's drawing
def _drawing(c, l, t, r, b) -> None:
    c.drawRect(_R(l, t, r, b), fill("#f2eee4"))
    w, h = r - l, b - t
    hz = t + h * 0.43
    for k in range(18):
        y = t + h * 0.05 + k * h * 0.02
        c.drawLine(l + w * 0.03, y, r - w * 0.03, y, stroke("#7a78a8", 9, 0.85))
    for k in range(22):
        y = hz + h * 0.04 + k * h * 0.023
        c.drawLine(l + w * 0.03, y, r - w * 0.03, y, stroke("#4a8a6a", 9, 0.85))
    c.drawLine(l + w * 0.03, hz, r - w * 0.03, hz, stroke("#2a5a3a", 14))
    for x in (0.12, 0.33, 0.7, 0.86):
        c.drawArc(_R(l + w * (x - 0.07), hz - h * 0.03, l + w * (x + 0.07), hz + h * 0.03), 180, 180, False,
                  stroke("#5ab04a", 12))
    hx = l + w * 0.1
    c.drawPath(poly([(hx, t + h * 0.22), (hx + w * 0.11, t + h * 0.12), (hx + w * 0.22, t + h * 0.22)]), stroke("#d8603a", 12))
    c.drawLine(hx + w * 0.02, t + h * 0.22, hx + w * 0.02, hz - h * 0.01, stroke("#e8c070", 10))
    c.drawLine(hx + w * 0.2, t + h * 0.22, hx + w * 0.2, hz - h * 0.01, stroke("#e8c070", 10))
    c.drawRect(_R(hx + w * 0.06, t + h * 0.3, hx + w * 0.1, hz), stroke("#8a5a30", 10))
    c.drawRect(_R(hx + w * 0.12, t + h * 0.24, hx + w * 0.16, t + h * 0.3), fill("#e8c040"))
    c.drawArc(_R(l + w * 0.79, t + h * 0.08, l + w * 0.89, t + h * 0.26), 100, 220, False, stroke("#e8c040", 14))
    bx = l + w * 0.6
    c.drawLine(bx, t + h * 0.26, bx, t + h * 0.38, stroke("#8a5a30", 10))
    c.drawLine(bx + w * 0.3, t + h * 0.26, bx + w * 0.3, t + h * 0.38, stroke("#8a5a30", 10))
    c.drawRect(_R(bx + w * 0.01, t + h * 0.3, bx + w * 0.29, t + h * 0.36), stroke("#d088c8", 9))
    c.drawCircle(bx + w * 0.05, t + h * 0.29, h * 0.03, fill("#b0b0b8"))
    gx = l + w * 0.5
    c.drawCircle(gx, hz + h * 0.06, h * 0.04, fill("#f0c8a0"))
    c.drawArc(_R(gx - h * 0.02, hz + h * 0.06, gx + h * 0.02, hz + h * 0.09), 20, 140, False, stroke("#2a2a2a", 6))
    c.drawRect(_R(gx - w * 0.025, hz + h * 0.1, gx + w * 0.025, hz + h * 0.4), fill("#e8c040"))
    for k in range(3):
        c.drawLine(gx - w * 0.02, hz + h * (0.17 + k * 0.07), gx + w * 0.02, hz + h * (0.17 + k * 0.07),
                   stroke("#d89030", 5))
    for sx in (-1, 1):
        c.drawLine(gx + sx * w * 0.025, hz + h * 0.12, gx + sx * w * 0.06, hz + h * 0.02, stroke("#e8c040", 10))
    c.drawLine(gx - w * 0.012, hz + h * 0.4, gx - w * 0.012, hz + h * 0.47, stroke("#f0c8a0", 8))
    c.drawLine(gx + w * 0.012, hz + h * 0.4, gx + w * 0.012, hz + h * 0.47, stroke("#f0c8a0", 8))
    c.drawArc(_R(l + w * 0.36, hz - h * 0.03, l + w * 0.42, hz + h * 0.01), 180, 180, False, stroke("#e070a0", 8))


def ins_child_drawing(p, size):
    """Child's crayon drawing held in two hands: house, moon, grandma in bed, girl in yellow (blurred room behind)."""
    s, c = _begin(size)
    _bokeh_bg(c, "#9a8a76", 4)
    c.save()
    c.rotate(-1.5, LW / 2, LH / 2)
    _shadow(c, rrect(1030, 180, 2740, 1450, 6), 30, 20, 0.5)
    _drawing(c, 1030, 180, 2740, 1450)
    c.restore()
    for x, ang in ((1120, 22), (2660, -22)):
        c.save()
        c.rotate(ang, x, 1500)
        c.drawPath(rrect(x - 70, 1280, x + 70, 2300, 70), fill("#d8a07a"))
        c.drawPath(oval(x, 1330, 50, 60), fill("#ecc0a0"))
        c.restore()
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


def ins_drawing_under_door(p, size):
    """A drawing slid out from under a wooden door onto floorboards (low angle)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, 1460), fill("#7a5a3c"))
    c.drawRect(_R(300, 20, 3540, 1220), stroke("#5a3e26", 30))
    c.drawRect(_R(0, 1300, LW, 1460), fill("#5a3e26"))
    c.drawRect(_R(0, 1460, LW, 1520), fill("#1a100a"))
    c.drawRect(_R(0, 1520, LW, LH), _lin((0, 1520), (0, LH), ["#8a6a48", "#5a4028"]))
    for k in range(-6, 8):
        c.drawLine(LW / 2 + k * 240, 1520, LW / 2 + k * 600, LH, stroke("#4a3420", 5))
    pth = poly([(1170, 1180), (2420, 1180), (2620, 1740), (1100, 1740)])
    c.drawPath(oval(1860, 1760, 820, 40), _blurred("#000000", 0.45, 20))
    c.drawPath(pth, _lin((0, 1180), (0, 1740), ["#f0ece2", "#d8d4c8"]))
    c.drawArc(_R(1330, 1290, 1800, 1460), 200, 140, False, stroke("#e89090", 14))
    c.drawArc(_R(1450, 1420, 1900, 1560), 200, 140, False, stroke("#e89090", 14))
    c.drawCircle(2000, 1320, 70, stroke("#f0d070", 12))
    _vignette(c, 0.5)
    return s.makeImageSnapshot()


# =================================================================== framed photo
def _figure(c, cx, base, h, shirt, hair, old=False) -> None:
    c.drawPath(rrect(cx - h * 0.2, base - h * 0.55, cx + h * 0.2, base, h * 0.08), fill(shirt))
    c.drawRect(_R(cx - h * 0.04, base - h * 0.66, cx + h * 0.04, base - h * 0.55), fill("#e8b890"))
    c.drawCircle(cx, base - h * 0.8, h * 0.17, fill("#ecc4a0"))
    if old:
        c.drawPath(oval(cx, base - h * 0.92, h * 0.18, h * 0.1), fill(hair))
        c.drawPath(rrect(cx - h * 0.19, base - h * 0.92, cx - h * 0.14, base - h * 0.7, 10), fill(hair))
        c.drawPath(rrect(cx + h * 0.14, base - h * 0.92, cx + h * 0.19, base - h * 0.7, 10), fill(hair))
    else:
        c.drawPath(oval(cx, base - h * 0.9, h * 0.18, h * 0.1), fill(hair))
        for sx in (-1, 1):
            c.drawPath(rrect(cx + sx * h * 0.2 - h * 0.03, base - h * 0.88, cx + sx * h * 0.2 + h * 0.03, base - h * 0.55, 12),
                       fill(hair))
            c.drawCircle(cx + sx * h * 0.2, base - h * 0.74, h * 0.03, fill(RED))
    for sx in (-0.07, 0.07):
        c.drawCircle(cx + sx * h, base - h * 0.81, h * 0.015, fill("#2a2a2a"))
    c.drawArc(_R(cx - h * 0.05, base - h * 0.76, cx + h * 0.05, base - h * 0.71), 20, 140, False, stroke("#a04040", 5))


def ins_framed_photo_grandma_girl(p, size):
    """Wooden frame on a shelf: smiling grandma (silver hair) and a girl in yellow by a house and a pond."""
    s, c = _begin(size)
    _bokeh_bg(c, "#8a8070", 6)
    l, t, r, b = 820.0, 80.0, 3240.0, 2080.0
    _shadow(c, rrect(l, t, r, b, 20), 40, 30, 0.6)
    c.drawPath(rrect(l, t, r, b, 20), _lin((l, t), (r, b), ["#8a5430", "#6a3e22", "#5a3018"]))
    c.drawRect(_R(l + 80, t + 80, r - 80, b - 80), stroke("#c8a050", 10))
    il, it, ir, ib = l + 140, t + 140, r - 140, b - 140
    c.drawRect(_R(il, it, ir, ib), _lin((0, it), (0, ib), ["#c8dce6", "#dce8ea"]))
    c.drawRect(_R(il, it + (ib - it) * 0.5, ir, ib), fill("#3a7a4a"))
    c.drawPath(poly([(ir - 900, it + 480), (ir - 520, it + 140), (ir - 140, it + 480)]), fill("#d8603a"))
    c.drawRect(_R(ir - 840, it + 480, ir - 200, it + 900), fill("#f2e6c8"))
    c.drawRect(_R(ir - 420, it + 560, ir - 300, it + 700), fill("#6a8aaa"))
    c.drawCircle(il + 380, it + 420, 300, fill("#4a8a3a"))
    c.drawRect(_R(il + 360, it + 600, il + 420, it + 900), fill("#7a4a2a"))
    c.drawPath(oval(il + 300, ib - 300, 200, 50), fill("#6aa84a"))
    _figure(c, il + 950, ib + 20, 1150, "#e8c040", "#2a2420")
    _figure(c, il + 1550, ib + 20, 1350, "#c8b8d8", "#c8c8cc", old=True)
    c.drawRect(_R(l + 140, b + 0, r - 140, LH), fill("#5a3a22"))
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


# =================================================================== padlock on door 3
def ins_padlock_door_duck(p, size):
    """Close-up: brass hasp + padlock on a dark wooden door with a duck sticker; optional stick pointing at it."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), fill("#3e2618"))
    for x in range(0, int(LW), 90):
        c.drawLine(x, 0, x, LH, stroke("#34200f", 4))
    c.drawRect(_R(400, 0, 3600, 900), stroke("#2a180c", 30))
    c.drawRect(_R(3600, 0, LW, LH), fill("#1e140c"))
    c.drawPath(rrect(560, 200, 960, 560, 80), fill("#c8a030"))
    c.drawCircle(1100, 220, 140, fill("#d8b040"))
    c.drawPath(poly([(1220, 200), (1360, 230), (1220, 260)]), fill("#e07030"))
    c.drawCircle(1120, 200, 18, fill("#2a1a0a"))
    c.drawArc(_R(620, 340, 900, 520), 200, 140, False, stroke("#a07a20", 14))
    c.drawPath(rrect(1500, 1000, 2800, 1300, 30), fill("#9a7438"))
    for x in (1750, 2150):
        c.drawCircle(x, 1150, 50, fill("#6a4c20"))
    c.drawPath(rrect(2640, 860, 3080, 1220, 20), fill("#a08040"))
    c.drawArc(_R(2600, 600, 3060, 1160), 180, 180, False, stroke("#9aa0a8", 70))
    c.drawPath(rrect(2480, 1080, 3200, 1800, 70), _lin((2480, 0), (3200, 0), ["#a88a40", "#c8a048", "#9a7a34"]))
    c.drawCircle(2840, 1370, 70, fill("#3a2a10"))
    c.drawRect(_R(2810, 1400, 2870, 1560), fill("#3a2a10"))
    if p.get("stick"):
        c.drawLine(1240, 330, 2600, 1460, stroke("#f2e6d4", 46))
        c.drawCircle(2600, 1460, 30, fill("#d8a040"))
    _vignette(c, 0.55)
    return s.makeImageSnapshot()


# =================================================================== keys in palm
def ins_house_keys_palm(p, size):
    """Open palm from below receiving a ring of brass keys with a red HOME tag; an old hand above (lilac sleeve)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), _rad(LW / 2, LH / 2, LW * 0.7, ["#6a4a34", "#3a2618"]))
    cx = LW / 2
    c.drawPath(poly([(cx - 520, LH), (cx + 520, LH), (cx + 440, 1640), (cx - 440, 1640)]), fill("#e8e0d0"))
    c.drawPath(rrect(cx - 520, 1220, cx + 520, 1720, 80), fill("#dca07a"))
    for k, (dx, h) in enumerate(((-420, 520), (-150, 620), (110, 640), (380, 540))):
        c.drawPath(rrect(cx + dx - 70, 1220 - h, cx + dx + 70, 1260, 70), fill("#dca07a"))
        c.drawPath(oval(cx + dx, 1220 - h + 60, 40, 46), fill("#f0c8b0"))
    c.save()
    c.rotate(-35, cx - 620, 1350)
    c.drawPath(rrect(cx - 820, 1250, cx - 520, 1430, 80), fill("#dca07a"))
    c.restore()
    for k in range(3):
        c.drawArc(_R(cx - 380, 1260 + k * 90, cx + 380, 1460 + k * 90), 200, 140, False, stroke("#b07a5a", 6))
    c.drawPath(poly([(cx - 600, 0), (cx + 600, 0), (cx + 300, 700), (cx - 300, 700)]), fill("#d4bede"))
    for row in range(2):
        for k in range(7):
            c.drawCircle(cx - 300 + k * 100, 200 + row * 180, 22, stroke("#ffffff", 5, 0.8))
    c.drawPath(oval(cx, 720, 330, 60), stroke("#3aa06a", 26))
    c.drawPath(rrect(cx - 260, 700, cx + 260, 1050, 80), fill("#f0c8a8"))
    c.drawPath(rrect(cx - 90, 1000, cx + 90, 1140, 40), fill("#f0c8a8"))
    c.drawCircle(cx, 1220, 110, stroke("#c8ccd2", 22))
    for dx, ang in ((-80, 8), (40, -4), (150, -14)):
        c.save()
        c.rotate(ang, cx + dx, 1300)
        c.drawPath(rrect(cx + dx - 26, 1300, cx + dx + 26, 1760, 12), fill("#d8b040"))
        c.drawPath(poly([(cx + dx - 26, 1700), (cx + dx + 30, 1720), (cx + dx - 10, 1760), (cx + dx + 26, 1790)]),
                   stroke("#b8902a", 10))
        c.restore()
    c.save()
    c.rotate(-14, cx + 400, 1640)
    c.drawPath(rrect(cx + 280, 1520, cx + 520, 1820, 20), fill(RED))
    text(c, p.get("tag", "HOME"), cx + 400, 1695, 70, "#ffffff", "bold", "center")
    c.restore()
    _vignette(c, 0.5)
    return s.makeImageSnapshot()


# =================================================================== wallet + cracked phone on a newspaper
def ins_wallet_phone_newspaper(p, size):
    """Top-down: newspaper on a wooden table, worn leather wallet with a card, black phone with a cracked screen."""
    s, c = _begin(size)
    _wood_top(c, "#6a4428")
    c.save()
    c.rotate(-1.5, LW / 2, LH / 2)
    l, t, r, b = 500.0, 300.0, 2900.0, 1900.0
    c.drawRect(_R(l, t, r, b), fill("#ece4cc"))
    c.drawRect(_R(l + 80, t + 80, l + 1500, t + 180), fill("#9a948a"))
    for col in range(5):
        x = l + 90 + col * 460
        for k in range(28):
            y = t + 280 + k * 54
            c.drawLine(x, y, x + 360 - (k % 4) * 30, y, stroke("#b8b0a0", 18))
    c.restore()
    c.save()
    c.rotate(-6, 3080, 520)
    c.drawRect(_R(2820, 200, 3560, 900), fill("#c8604a"))
    for k in range(2):
        c.drawLine(2860, 380 + k * 240, 3540, 420 + k * 240, stroke("#f0c0b0", 10))
    c.restore()
    c.drawRect(_R(220, 1460, 1000, 2000), fill("#8a9ab0"))
    for k in range(2):
        c.drawLine(260, 1640 + k * 200, 980, 1600 + k * 200, stroke("#6a7a90", 8))
    wl, wt = 960.0, 1020.0
    c.drawPath(rrect(wl + 20, wt + 40, wl + 900, wt + 600, 50), _blurred("#000000", 0.5, 20))
    c.drawPath(rrect(wl, wt, wl + 880, wt + 560, 50), fill("#8a5430"))
    c.drawPath(rrect(wl + 40, wt + 40, wl + 840, wt + 520, 36), stroke("#e8c8a0", 6, 0.7))
    c.drawRect(_R(wl + 520, wt - 70, wl + 760, wt + 40), fill("#f6f6f4"))
    c.drawRect(_R(wl + 520, wt - 70, wl + 760, wt - 30), fill("#3a6ac8"))
    c.save()
    c.rotate(14, 2400, 1100)
    c.drawPath(rrect(2120, 560, 2680, 1640, 70), _blurred("#000000", 0.5, 24))
    c.drawPath(rrect(2100, 540, 2660, 1620, 70), fill("#101114"))
    c.drawPath(rrect(2130, 570, 2630, 1590, 56), fill("#1a1c22"))
    _crack(c, 2330, 880, 700, 6, seed=9)
    c.restore()
    _vignette(c, 0.55)
    return s.makeImageSnapshot()


# =================================================================== ID card
def ins_id_card_generic(p, size):
    """Generic ID card held between fingers (blurred room): name with initials, date of birth, age, photo silhouette."""
    s, c = _begin(size)
    _bokeh_bg(c, "#8a7a68", 8)
    c.save()
    c.rotate(-4, LW / 2, LH / 2)
    l, t, r, b = 1000.0, 360.0, 2960.0, 1600.0
    _shadow(c, rrect(l, t, r, b, 60), 30, 24, 0.5)
    c.drawPath(rrect(l, t, r, b, 60), _lin((l, t), (r, b), ["#f6f2f6", "#e8e4ee", "#eef2f2"]))
    c.save()
    c.clipPath(rrect(l, t, r, b, 60))
    for k in range(-30, 40):
        c.drawLine(l + k * 60, t, l + k * 60 + 600, b, stroke("#d8d4e0", 6, 0.6))
    c.restore()
    text(c, p.get("title", "IDENTITY CARD"), l + 80, t + 150, 90, "#1e2430", "bold")
    text(c, p.get("number", "No. 1 7398 00xxx xx x"), l + 80, t + 230, 50, "#6a6e78", "semibold")
    text(c, p.get("name", "Mr. T. J."), l + 80, t + 450, 110, "#1e2430", "bold")
    text(c, p.get("born", "Born 4 Mar 1995"), l + 80, t + 600, 64, "#3a3e48", "semibold")
    text(c, p.get("age", "Age 30"), l + 80, t + 720, 64, "#1e2430", "bold")
    text(c, p.get("address", "Address: Town district"), l + 80, t + 840, 48, "#6a6e78", "semibold")
    pl, pt = r - 520, t + 330
    c.drawRect(_R(pl, pt, pl + 420, pt + 560), fill("#c8d0dc"))
    c.drawCircle(pl + 210, pt + 230, 120, fill("#9a6a48"))
    c.drawPath(oval(pl + 210, pt + 140, 120, 60), fill("#1e1a18"))
    c.drawPath(rrect(pl + 60, pt + 380, pl + 360, pt + 600, 60), fill("#1e1e22"))
    c.restore()
    c.drawPath(rrect(1060, 1460, 1260, 2300, 100), fill("#d8a07a"))
    c.drawPath(oval(1160, 1520, 70, 90), fill("#ecc0a0"))
    for k in range(3):
        c.drawPath(oval(3010, 640 + k * 230, 90, 110), fill("#d8a07a"))
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


# =================================================================== phone screens
def _screen_video_gallery(c, sl, st, sr, sb, d: dict) -> None:
    sw, sh = sr - sl, sb - st
    c.drawRect(_R(sl, st, sr, sb), fill("#0c0d10"))
    text(c, d.get("title", "Latest videos"), sl + sw * 0.08, st + sh * 0.09, sh * 0.032, "#ffffff", "bold")
    tl, tt, tr, tb = sl + sw * 0.06, st + sh * 0.13, sr - sw * 0.06, st + sh * 0.5
    c.drawPath(rrect(tl, tt, tr, tb, sh * 0.012), fill("#1e2a2a"))
    c.drawRect(_R(tl + sw * 0.28, tt + sh * 0.05, tr - sw * 0.28, tb), fill("#4a2a1a"))
    c.drawRect(_R(tl + sw * 0.32, tt + sh * 0.08, tr - sw * 0.32, tt + sh * 0.2), stroke("#6a3a22", 4))
    c.drawCircle(tr - sw * 0.33, tt + sh * 0.25, sh * 0.008, fill("#c8a040"))
    c.drawCircle((tl + tr) / 2, (tt + tb) / 2, sh * 0.04, fill("#f2f2f2", 0.9))
    c.drawPath(poly([((tl + tr) / 2 - sh * 0.012, (tt + tb) / 2 - sh * 0.02), ((tl + tr) / 2 + sh * 0.02, (tt + tb) / 2),
                     ((tl + tr) / 2 - sh * 0.012, (tt + tb) / 2 + sh * 0.02)]), fill("#1a1a1a"))
    c.drawRect(_R(tl, tb - sh * 0.04, tr, tb), fill("#000000", 0.4))
    text(c, d.get("stamp", "15 Nov - 03:00"), sl + sw * 0.08, st + sh * 0.56, sh * 0.024, "#e8e8ec", "semibold")
    text(c, d.get("sub", "Night 7"), sl + sw * 0.08, st + sh * 0.6, sh * 0.02, "#8a8e96", "semibold")
    for k in range(3):
        x = sl + sw * (0.06 + k * 0.31)
        c.drawPath(rrect(x, st + sh * 0.65, x + sw * 0.28, st + sh * 0.8, sh * 0.01), fill(["#1e2a26", "#2a2624", "#22283a"][k]))
    if d.get("cracked", True):
        _crack(c, sr - sw * 0.1, st + sh * 0.08, sh * 0.6, sh * 0.002, seed=4)


def _screen_search(c, sl, st, sr, sb, d: dict) -> None:
    sw, sh = sr - sl, sb - st
    c.drawRect(_R(sl, st, sr, sb), fill("#0c0d10"))
    _status_bar(c, sl, st + sh * 0.012, sr, sh * 0.045, d.get("time") or "09:12")
    c.drawPath(rrect(sl + sw * 0.05, st + sh * 0.08, sr - sw * 0.05, st + sh * 0.125, sh * 0.012), fill("#2a2d34"))
    c.drawCircle(sl + sw * 0.11, st + sh * 0.102, sh * 0.009, stroke("#aab0bc", sh * 0.003))
    text(c, d.get("query", "Lotus Village house history"), sl + sw * 0.16, st + sh * 0.11, sh * 0.019, "#c8ccd4", "semibold",
         max_w=sw * 0.75)
    res = d.get("results") or [
        ("news-site.com", "Girl, 8, drowns in lotus pond while grandma sleeps", "12 Nov, 6 years ago - family says she went out at night"),
        ("forum.com", "House by the pond at the village end - anyone know its history?", "Posted: house sitter wanted every year, 5,000 a night..."),
        ("news-site.com", "House sitter missing? Police: took the money and went home", "Local news - last year"),
    ]
    y = st + sh * 0.17
    for site, head, sub in res:
        text(c, site, sl + sw * 0.06, y, sh * 0.016, "#9aa0aa", "semibold")
        text(c, head, sl + sw * 0.06, y + sh * 0.035, sh * 0.022, "#8ab4ff", "bold", max_w=sw * 0.88)
        text(c, sub, sl + sw * 0.06, y + sh * 0.065, sh * 0.016, "#c8ccd4", "semibold", max_w=sw * 0.88)
        y += sh * 0.12


def _screen_post(c, sl, st, sr, sb, d: dict) -> None:
    sw, sh = sr - sl, sb - st
    c.drawRect(_R(sl, st, sr, sb), fill("#16181d"))
    c.drawRect(_R(sl, st + sh * 0.06, sr, st + sh * 0.12), fill("#1e2128"))
    c.drawPath(rrect(sl + sw * 0.05, st + sh * 0.068, sl + sw * 0.13, st + sh * 0.11, sh * 0.008), fill("#2e7cf6"))
    text(c, d.get("group", "Odd Jobs - Local"), sl + sw * 0.17, st + sh * 0.098, sh * 0.02, "#e8eaee", "bold")
    c.drawCircle(sl + sw * 0.12, st + sh * 0.16, sh * 0.025, fill("#c8ccd2"))
    text(c, d.get("author", "P. W."), sl + sw * 0.2, st + sh * 0.155, sh * 0.02, "#e8eaee", "bold")
    text(c, d.get("when", "2 hrs - Public"), sl + sw * 0.2, st + sh * 0.18, sh * 0.015, "#8a8e96", "semibold")
    lines = d.get("lines") or [("House sitter wanted, 7 nights", "#ffffff", 0.026), ("5,000 a night", "#e8c040", 0.028),
                               ("Nothing to do, just sleep", "#e8eaee", 0.02), ("Old house by the pond - message me", "#e8eaee", 0.02)]
    y = st + sh * 0.25
    for ln, col, fs in lines:
        text(c, ln, sl + sw * 0.06, y, sh * fs, col, "bold", max_w=sw * 0.88)
        y += sh * (fs + 0.022)
    il, it, ir, ib = sl, st + sh * 0.44, sr, st + sh * 0.68
    c.drawRect(_R(il, it, ir, ib), _lin((0, it), (0, ib), ["#e8a070", "#c8987a"]))
    c.drawRect(_R(il, it + (ib - it) * 0.55, ir, ib), fill("#3a6a3a"))
    hx = il + sw * 0.3
    c.drawPath(poly([(hx - sw * 0.03, it + (ib - it) * 0.4), (hx + sw * 0.17, it + (ib - it) * 0.15),
                     (hx + sw * 0.37, it + (ib - it) * 0.4)]), fill("#a8402a"))
    c.drawRect(_R(hx, it + (ib - it) * 0.4, hx + sw * 0.34, it + (ib - it) * 0.75), fill("#f2ece0"))
    c.drawPath(oval(il + sw * 0.5, it + (ib - it) * 0.86, sw * 0.3, (ib - it) * 0.08), fill("#24404a"))
    c.drawCircle(ir - sw * 0.2, it + (ib - it) * 0.5, sw * 0.1, fill("#2e5a2a"))
    c.drawCircle(sl + sw * 0.08, st + sh * 0.72, sh * 0.009, fill("#2e7cf6"))
    text(c, "12", sl + sw * 0.11, st + sh * 0.727, sh * 0.016, "#c8ccd4", "semibold")
    text(c, "47 comments", sr - sw * 0.06, st + sh * 0.727, sh * 0.016, "#8a8e96", "semibold", "right")
    c.drawLine(sl + sw * 0.05, st + sh * 0.75, sr - sw * 0.05, st + sh * 0.75, stroke("#2a2d34", 2))
    for k, lab in enumerate(("Like", "Comment", "Message")):
        text(c, lab, sl + sw * (0.17 + k * 0.33), st + sh * 0.785, sh * 0.017, "#2e7cf6" if k == 2 else "#c8ccd4",
             "semibold", "center")


SCREENS = {"video_gallery": _screen_video_gallery, "search": _screen_search, "social_post": _screen_post}


def _phone(screen, defaults):
    from .insertgen_batch2 import _phone_in_hand

    def run(p, size):
        q = dict(defaults)
        q.update(p or {})
        return _phone_in_hand(screen, q, size)
    return run


# =================================================================== breaking news on TV
def ins_news_breaking_pond(p, size):
    """TV news frame: house behind a lotus pond with police tape, reporter silhouette, BREAKING ticker."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, 900), _lin((0, 0), (0, 900), ["#8aa0b0", "#b0c0c8"]))
    c.drawPath(poly([(0, 900), (1200, 860), (2400, 900), (LW, 860), (LW, LH), (0, LH)]), fill("#4a7a3a"))
    c.drawRect(_R(2300, 200, 3640, 980), fill("#ece2cc"))
    c.drawPath(poly([(2200, 220), (2970, -160), (3740, 220)]), fill("#c8583a"))
    c.drawPath(oval(2400, 1500, 1700, 360), fill("#2a5050"))
    for (x, y) in ((1300, 1500), (2400, 1650), (3200, 1420), (1900, 1380)):
        c.drawPath(oval(x, y, 220, 60), fill("#5a9a4a"))
    for k in range(40):
        x0 = 1000 + k * 72
        c.drawRect(_R(x0, 1160 - k * 2, x0 + 72, 1210 - k * 2), fill("#e8c030" if k % 2 else "#1a1a1a"))
    c.drawPath(rrect(70, 160, 1000, 2000, 450), fill("#1e2840"))
    c.drawCircle(400, 520, 270, fill("#d8a07a"))
    c.drawPath(oval(400, 330, 300, 130), fill("#1a1210"))
    c.drawRect(_R(0, 1780, LW, 2100), fill("#141824"))
    c.drawRect(_R(0, 1780, 1000, 2100), fill("#8a1e1e"))
    text(c, p.get("tag", "BREAKING"), 500, 1980, 110, "#f2f2f2", "bold", "center")
    text(c, p.get("headline", "Girl, 8, drowns in a lotus pond at night"), 1080, 1980, 96, "#e8e8ec", "bold", max_w=2700)
    text(c, p.get("place", "6 years ago - Town district"), 60, 100, 70, "#f2f2f2", "semibold")
    for y in range(0, int(LH), 6):
        c.drawLine(0, y, LW, y, stroke("#000000", 1, 0.08))
    _vignette(c, 0.5)
    return s.makeImageSnapshot()


# =================================================================== pay-per-night cards
def ins_night_pay_cards(p, size):
    """Row of cards 'NIGHT 1..n' each with 5,000 and a moon, formula below (dark backdrop)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), _rad(LW / 2, LH / 2, LW * 0.6, ["#2a2420", "#0e0c0a"]))
    n = int(p.get("nights", 5))
    for k in range(n):
        x = (LW - (n * 430 - 50)) / 2 + k * 430
        c.drawPath(rrect(x, 480, x + 380, 920, 30), fill("#c8ccd0" if k < n - 1 else "#b0b4b8"))
        c.drawArc(_R(x + 150, 520, x + 230, 600), 60, 240, False, stroke("#2a3460", 12))
        text(c, f"NIGHT {k + 1}", x + 190, 690, 62, "#2a3460", "bold", "center")
        text(c, p.get("amount", "5,000"), x + 190, 830, 96, "#2a8a5a", "extrabold", "center")
    text(c, p.get("formula", "5,000 x 7"), LW / 2, 1200, 160, "#c8c8c8", "bold", "center")
    return s.makeImageSnapshot()


# =================================================================== attic floor items
def ins_attic_floor_camera(p, size):
    """Attic floorboards: rolled bedding, instant camera with a fan of dark photos, water bottle, pill bottle."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, 1000), fill("#140c08"))
    for k in range(-12, 13):
        c.drawLine(LW / 2 + k * 160, 1000, LW / 2 + k * 380, -60, stroke("#3a2618", 22))
    c.drawPath(poly([(2800, 0), (2900, 0), (2200, 1000), (2000, 1000)]), fill("#fff0c8", 0.1))
    c.drawRect(_R(0, 1000, LW, LH), _lin((0, 1000), (0, LH), ["#5a3a24", "#3a2414"]))
    for k in range(-8, 9):
        c.drawLine(LW / 2 + k * 200, 1000, LW / 2 + k * 600, LH, stroke("#3a2414", 5))
    c.drawPath(poly([(60, 1500), (1700, 1460), (1800, 1900), (0, 2000)]), fill("#5a5e6a"))
    c.drawPath(rrect(120, 1380, 560, 1560, 70), fill("#d8d8d4"))
    cx, cy = 1700.0, 1640.0
    for k in range(5):
        c.save()
        c.rotate(-20 + k * 12, cx + 220, cy + 300)
        c.drawRect(_R(cx + 160, cy - 160, cx + 460, cy + 200), fill("#f2f2ee"))
        c.drawRect(_R(cx + 190, cy - 130, cx + 430, cy + 100), fill(["#1a2a2a", "#22283a", "#1e2420", "#2a2a2e", "#1a2224"][k]))
        c.drawPath(oval(cx + 310, cy, 70, 34), fill("#3a4a44", 0.7))
        c.restore()
    c.drawPath(rrect(cx - 300, cy - 260, cx + 220, cy + 160, 40), fill("#ece8e0"))
    c.drawPath(rrect(cx - 300, cy - 300, cx + 60, cy - 200, 26), fill("#ece8e0"))
    c.drawPath(rrect(cx - 250, cy - 280, cx - 140, cy - 210, 10), fill("#3a4a6a"))
    c.drawCircle(cx - 60, cy - 20, 140, fill("#2a2a2e"))
    c.drawCircle(cx - 60, cy - 20, 80, fill("#5a6a8a"))
    c.drawPath(rrect(2700, 1120, 2900, 1720, 50), fill("#c8ccd4"))
    c.drawPath(rrect(2730, 1060, 2870, 1140, 14), fill(RED))
    c.drawPath(rrect(3140, 1360, 3320, 1680, 30), fill("#f2f0ea"))
    c.drawRect(_R(3170, 1460, 3290, 1540), fill("#d8a040"))
    for k in range(3):
        c.drawCircle(3400 + k * 50, 1690 - (k % 2) * 20, 22, fill("#f2f2f2"))
    c.drawRect(_R(1160, 1980, 1700, 2060), fill("#2a1e1a"))
    c.drawRect(_R(1160, 1980, 1260, 2060), fill(RED))
    _vignette(c, 0.55)
    return s.makeImageSnapshot()


# =================================================================== wet hand on the knob
def ins_wet_hand_doorknob(p, size):
    """Pale, wet, grey-green hand gripping a door knob on a dark wooden door, water drops on the skin (ghost cue)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), fill("#4a4632"))
    for x in range(0, int(LW), 80):
        c.drawLine(x, 0, x, LH, stroke("#3a3626", 5))
    c.drawRect(_R(3240, 0, 3340, LH), fill("#2a2818"))
    c.drawCircle(2930, 180, 70, fill("#7a7a64"))
    c.drawCircle(2930, 180, 36, fill("#1a1a14"))
    c.drawPath(oval(1860, 900, 280, 70), fill("#2a281c"))
    c.drawPath(oval(1460, 1000, 90, 150), fill("#2a281c"))
    c.drawLine(1460, 1150, 1460, 1700, stroke("#2a281c", 14, 0.6))
    c.save()
    c.rotate(-36, 1200, 1500)
    c.drawPath(rrect(-200, 1360, 1200, 1640, 120), fill("#8a9078"))
    c.drawPath(rrect(1050, 1340, 1320, 1660, 40), fill("#6a6e5a"))
    c.drawPath(rrect(1280, 1300, 1980, 1700, 170), fill("#b8bea8"))
    for k in range(4):
        c.drawPath(oval(1940, 1350 + k * 90, 70, 50), fill("#c8cebc"))
    c.drawPath(oval(1640, 1720, 110, 60), fill("#c8cebc"))
    for (x, y) in ((1500, 1420), (1600, 1520), (1700, 1430), (1820, 1560), (1640, 1600)):
        c.drawPath(oval(x, y, 16, 24), fill("#e8eedc"))
    for x in range(100, 1000, 220):
        c.drawPath(oval(x, 1500, 70, 40), fill("#6a705a"))
    c.restore()
    _vignette(c, 0.6)
    return s.makeImageSnapshot()


# =================================================================== footprints on stepping stones
def ins_footprints_stepping_stones(p, size):
    """Lawn with stepping stones and wet bare footprints leading from the terrace to the lotus pond (top-down-ish)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, 420), fill("#3a6a62"))
    rng = random.Random(3)
    for _ in range(14):
        x, y = rng.uniform(0, LW), rng.uniform(40, 380)
        c.drawPath(oval(x, y, 160, 60), fill("#5a9a4a"))
    c.drawRect(_R(0, 400, LW, 430), fill("#7a5032"))
    c.drawRect(_R(0, 430, LW, LH), _lin((0, 430), (0, LH), ["#5a8a3a", "#6a9a4a"]))
    c.drawPath(poly([(560, 1300), (3280, 1300), (LW, LH), (0, LH)]), fill("#b0a898"))
    c.drawRect(_R(560, 1300, 3280, 1440), fill("#bcb4a4"))
    for k in range(8):
        y = 520 + k * 110
        w = 150 + k * 22
        c.drawPath(oval(1920 + (k % 2) * 20, y, w, 28 + k * 5), fill("#d8ceb8"))
    for k in range(12):
        y = 500 + k * 140
        x = 1920 + (40 if k % 2 else -30)
        sc = 0.6 + k * 0.08
        c.drawPath(rrect(x - 22 * sc, y - 50 * sc, x + 22 * sc, y + 50 * sc, 22 * sc), fill("#8a7a62", 0.7))
        for t_ in range(5):
            c.drawCircle(x - 18 * sc + t_ * 9 * sc, y + 62 * sc, 6 * sc, fill("#8a7a62", 0.6))
    c.drawPath(oval(1100, 1880, 200, 60), fill("#6a6a60", 0.5))
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


# =================================================================== myna in cage
def ins_myna_cage(p, size):
    """Close-up: black myna bird with orange beak and yellow wattle behind cage bars (blurred porch)."""
    s, c = _begin(size)
    _bokeh_bg(c, "#b49a7a", 9)
    c.drawRect(_R(0, 300, 600, 2160), _blurred("#e0804a", 0.5, 80))
    cx, cy = LW / 2, 1150.0
    c.drawCircle(cx, cy + 120, 480, fill("#221c1c"))
    c.drawCircle(cx + 120, cy - 380, 320, fill("#221c1c"))
    c.drawPath(poly([(cx + 400, cy - 470), (cx + 720, cy - 420), (cx + 420, cy - 320)]), fill("#f0902a"))
    c.drawCircle(cx + 200, cy - 420, 70, fill("#ece4c8"))
    c.drawCircle(cx + 210, cy - 420, 36, fill("#1a1410"))
    c.drawPath(poly([(cx - 40, cy - 280), (cx + 80, cy - 300), (cx + 60, cy - 120), (cx + 10, cy - 100)]), fill("#a8902a"))
    c.drawArc(_R(cx - 280, cy + 20, cx + 280, cy + 300), 200, 140, False, stroke("#3a3c5a", 40))
    c.drawPath(oval(cx, cy + 260, 230, 70), fill("#9a9aa0"))
    c.drawPath(poly([(cx - 420, cy + 330), (cx - 900, cy + 660), (cx - 380, cy + 560)]), fill("#221c1c"))
    for dx in (-80, 140):
        c.drawLine(cx + dx, cy + 560, cx + dx + 10, cy + 860, stroke("#c8a030", 26))
    for k in range(11):
        x = 140 + k * 360
        c.drawLine(x, 0, x + (k - 5) * 20, LH, stroke("#7a5a3a", 28, 0.85))
    _vignette(c, 0.5)
    return s.makeImageSnapshot()


# =================================================================== CHAIRS (priority props)
def _floor_room(c, wall="#3a3430", floor="#2a2420", horizon=1500) -> None:
    c.drawRect(_R(0, 0, LW, horizon), fill(wall))
    c.drawRect(_R(0, horizon, LW, LH), _lin((0, horizon), (0, LH), [floor, shade(floor, -0.3)]))
    c.drawRect(_R(0, horizon - 30, LW, horizon), fill(shade(wall, -0.2)))


def ins_empty_chair(p, size):
    """One empty chair alone in a dim room under a cone of light (kind = any seat id from render/seats.py)."""
    s, c = _begin(size)
    _floor_room(c, p.get("wall", "#3a3430"), p.get("floor", "#2a2420"))
    c.drawPath(poly([(LW / 2 - 140, 0), (LW / 2 + 140, 0), (LW / 2 + 900, LH), (LW / 2 - 900, LH)]),
               fill("#fff0c8", float(p.get("beam", 0.1))))
    c.drawPath(oval(LW / 2, 1900, 900, 160), fill("#fff0c8", 0.12))
    c.save()
    c.translate(LW / 2 - 40, 0)
    if p.get("flip"):
        c.scale(-1, 1)
    k = float(p.get("scale", 2.6))
    floor = 1900.0
    c.translate(0, floor)
    c.scale(k, k)
    seats.draw_seat(c, p.get("kind", "wooden_chair"), 0, 0, -230)
    c.restore()
    _vignette(c, float(p.get("vignette", 0.65)))
    return s.makeImageSnapshot()


def ins_street_stool_red(p, size):
    """Red plastic street stool on a sidewalk by a fruit-cart wheel (daylight)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, 1300), _lin((0, 0), (0, 1300), ["#d8d0c0", "#c8c0b0"]))
    for x in range(0, int(LW), 520):
        c.drawPath(oval(x + 200, 700, 200, 70), fill("#bcb4a4"))
    c.drawRect(_R(0, 1300, LW, LH), _lin((0, 1300), (0, LH), ["#8a8a86", "#6a6a66"]))
    for x in range(0, int(LW), 400):
        c.drawLine(x, 1300, x - 300, LH, stroke("#7a7a76", 5))
    c.drawCircle(3300, 1300, 520, fill("#1e1e22"))
    c.drawCircle(3300, 1300, 300, fill("#b0b4ba"))
    c.drawRect(_R(2700, 0, LW, 700), fill("#2a8a5a"))
    c.save()
    c.translate(LW / 2 - 200, 1950)
    c.scale(3.0, 3.0)
    seats.draw_seat(c, p.get("kind", "plastic_stool"), 0, 0, -230)
    c.restore()
    _vignette(c, 0.35)
    return s.makeImageSnapshot()


# =================================================================== registration
INSERTS = {
    "fridge_rules_note": ins_fridge_rules_note,
    "fridge_rules_note_rule4": _with(ins_fridge_rules_note, rule4=True),
    "fridge_rules_note_stick": _with(ins_fridge_rules_note, stick=True),
    "child_drawing_house": ins_child_drawing,
    "drawing_under_door": ins_drawing_under_door,
    "framed_photo_grandma_girl": ins_framed_photo_grandma_girl,
    "padlock_door_duck": ins_padlock_door_duck,
    "padlock_door_duck_stick": _with(ins_padlock_door_duck, stick=True),
    "house_keys_palm": ins_house_keys_palm,
    "wallet_phone_newspaper": ins_wallet_phone_newspaper,
    "id_card_generic": ins_id_card_generic,
    "phone_video_gallery_cracked": _phone("video_gallery", {"bg": "blur_location"}),
    "phone_search_pond_history": _phone("search", {"bg": "blur_location"}),
    "phone_bank_777": _phone("bank", {"bg": "blur_location", "bank_name": "LOTUS BANK", "account": "SAVINGS - xxx-x-x4521-x",
                                      "balance": "777.00", "header_from": "#1e7a4a", "header_to": "#2a9a5a",
                                      "transactions": [{"label": "Mr. P. - house-sitting, night 1", "amount": "+5,000.00",
                                                        "date": "just now"}]}),
    "phone_job_post_house_sitter": _phone("social_post", {"bg": "dark_vignette"}),
    "news_breaking_pond": ins_news_breaking_pond,
    "night_pay_cards": ins_night_pay_cards,
    "attic_floor_camera": ins_attic_floor_camera,
    "wet_hand_doorknob": ins_wet_hand_doorknob,
    "footprints_stepping_stones": ins_footprints_stepping_stones,
    "myna_cage_closeup": ins_myna_cage,
    "empty_chair_dark": ins_empty_chair,
    "empty_rocking_chair": _with(ins_empty_chair, kind="rocking_chair", wall="#2e2a34", floor="#241e1c", beam=0.14),
    "empty_wheelchair": _with(ins_empty_chair, kind="wheelchair", wall="#3a4a46", floor="#2a3230", beam=0.08),
    "street_stool_red": ins_street_stool_red,
}

TAGS = {
    "fridge_rules_note": ["rules", "house rules", "note on fridge", "house sitter", "porch light", "room 3"],
    "fridge_rules_note_rule4": ["rules", "rule 4", "red crayon", "unfinished rule", "warning"],
    "fridge_rules_note_stick": ["rules", "writing", "stick", "red wax", "note on fridge"],
    "child_drawing_house": ["child drawing", "crayon", "house", "grandma", "girl in yellow", "moon"],
    "drawing_under_door": ["drawing", "slid under door", "message", "ghost child", "floor"],
    "framed_photo_grandma_girl": ["photo frame", "grandma", "granddaughter", "family photo", "lotus pond"],
    "padlock_door_duck": ["padlock", "locked door", "room 3", "duck sticker", "forbidden room"],
    "padlock_door_duck_stick": ["padlock", "pointing stick", "do not enter", "room 3"],
    "house_keys_palm": ["house keys", "key ring", "handing keys", "home tag", "palm"],
    "wallet_phone_newspaper": ["wallet", "cracked phone", "newspaper", "belongings", "missing person"],
    "id_card_generic": ["id card", "identity card", "missing man", "evidence"],
    "phone_video_gallery_cracked": ["phone", "cracked screen", "video", "recording", "night 7"],
    "phone_search_pond_history": ["phone", "search results", "news", "drowning", "village history"],
    "phone_bank_777": ["phone", "bank app", "balance", "777", "payment", "transfer"],
    "phone_job_post_house_sitter": ["phone", "job post", "house sitter", "5000 a night", "social media"],
    "news_breaking_pond": ["breaking news", "tv news", "police tape", "lotus pond", "drowning"],
    "night_pay_cards": ["pay", "per night", "money", "nights count", "5000"],
    "attic_floor_camera": ["attic", "instant camera", "photos", "bedding", "pills", "evidence"],
    "wet_hand_doorknob": ["wet hand", "door knob", "ghost", "drowned", "knocking"],
    "footprints_stepping_stones": ["footprints", "wet footprints", "stepping stones", "pond", "ghost trail"],
    "myna_cage_closeup": ["myna", "bird", "birdcage", "talking bird", "porch"],
    "empty_chair_dark": ["chair", "empty chair", "wooden chair", "dark room", "spotlight"],
    "empty_rocking_chair": ["chair", "rocking chair", "empty", "creepy", "grandma"],
    "empty_wheelchair": ["chair", "wheelchair", "empty", "hospital", "patient"],
    "street_stool_red": ["chair", "plastic stool", "red stool", "street stall", "sidewalk"],
}

PROPS = {k: [k] for k in INSERTS}
PROPS.update({
    "fridge_rules_note": ["house_rules", "rules_on_fridge"],
    "child_drawing_house": ["child_drawing", "crayon_drawing"],
    "framed_photo_grandma_girl": ["family_photo_frame", "grandma_photo"],
    "padlock_door_duck": ["padlock", "locked_room"],
    "house_keys_palm": ["house_keys", "keys_in_palm"],
    "id_card_generic": ["identity_card", "id_card_closeup"],
    "empty_chair_dark": ["empty_chair", "chair"],
    "empty_rocking_chair": ["rocking_chair"],
    "empty_wheelchair": ["wheelchair"],
    "street_stool_red": ["red_stool", "plastic_stool"],
    "myna_cage_closeup": ["myna", "bird_cage_closeup"],
})
