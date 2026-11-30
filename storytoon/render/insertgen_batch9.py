"""Batch-9 inserts -- the condo-tower outbreak story (provenance 'procedural_library').

Tower cross-section (helipad / penthouse / our unit, or a sound coming from the room below), fridge shelf of 48 water
bottles, three bottles + mug on a counter, red elevator shaft looking down, walkie-talkie, phone lock screen with a
message and an outgoing call, sink with blood swirling into the drain, wedding ring on a dark table, blue scarf on a bed
and outside a door, key turning in a door lock, hand holding a spare key, fisheye peephole view of the corridor,
camera viewfinder over the wedding hall, framed wedding photo.

ALL baked text is ENGLISH and generic (people are initials). Pure ASCII source. Loaded by insertgen like batches 2-8.
"""
from __future__ import annotations

import math
import random

import skia

from .insertgen import _lin, _rad, text
from .insertgen_batch2 import LH, LW, _begin, _blurred, _vignette
from .insertgen_batch8 import _phone, _with
from .skutil import fill, oval, poly, rrect, shade, stroke

GOLD = "#d8b048"
RED = "#c8352e"


def _R(l, t, r, b) -> skia.Rect:
    return skia.Rect.MakeLTRB(l, t, r, b)


def _scene_bg(c, scene_id: str, tod: str, sigma: float = 0.0, dim: float = 0.0) -> None:
    """Draw a batch-9 location as the backdrop (optionally blurred / dimmed)."""
    from . import locgen  # noqa: F401  (registers batch 9)
    from .locgen_batch9 import LIBRARY_SCENES
    img = LIBRARY_SCENES[scene_id](tod).composite()
    p = skia.Paint(AntiAlias=True)
    if sigma:
        p.setImageFilter(skia.ImageFilters.Blur(sigma, sigma, skia.TileMode.kClamp, None))
    c.drawImageRect(img, _R(0, 0, LW, LH), skia.SamplingOptions(skia.FilterMode.kLinear), p)
    if dim:
        c.drawRect(_R(0, 0, LW, LH), fill("#000000", dim))


def _hand(c, x, y, s_=1.0, skin="#b07a50", sleeve="#1e1e22", ang=0.0) -> None:
    """Cartoon fist from the lower right, thumb and index pinching at (x, y)."""
    c.save()
    c.translate(x, y)
    c.rotate(ang)
    c.scale(s_, s_)
    c.drawPath(poly([(160, 120), (900, 40), (980, 520), (260, 560)]), fill(sleeve))
    c.drawPath(rrect(-40, 60, 300, 460, 120), fill(skin))
    for k in range(4):
        c.drawPath(rrect(-60, 80 + k * 90, 110, 170 + k * 90, 45), fill(shade(skin, 0.05)))
        c.drawPath(rrect(-60, 80 + k * 90, 110, 170 + k * 90, 45), stroke(shade(skin, -0.3), 5))
    c.drawPath(rrect(-40, -40, 200, 60, 50), fill(skin))
    c.drawPath(rrect(-40, -40, 200, 60, 50), stroke(shade(skin, -0.3), 5))
    c.drawPath(oval(-10, 10, 26, 22), fill("#f0d0c0"))
    c.restore()


# =================================================================== tower cross-section
def ins_tower_cross_section(p, size):
    """Blueprint cross-section of a 33-floor tower with marked floors and a dashed route up the stairs."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), _rad(LW / 2, LH / 2, LW * 0.7, ["#14203a", "#070c18"]))
    c.drawPath(rrect(1020, 70, 2820, 2110, 30), fill("#0e1a30"))
    c.drawPath(rrect(1020, 70, 2820, 2110, 30), stroke("#3a5a8a", 5))
    for x in range(1060, 2800, 80):
        c.drawLine(x, 300, x, 2150, stroke("#1e3050", 2))
    for y in range(300, 2150, 80):
        c.drawLine(1060, y, 2790, y, stroke("#1e3050", 2))
    text(c, p.get("title", "RIVERLINE TOWER - 33 FLOORS"), 1100, 200, 64, "#f2f2f2", "bold")
    text(c, "CROSS-SECTION", 1100, 270, 36, "#8aa0c8", "bold")
    bl, br, top, bot = 1380, 2080, 360, 2060
    fh = (bot - top) / 33
    c.drawRect(_R(bl, top, br, bot), fill("#1a2a48"))
    for f in range(34):
        y = bot - f * fh
        c.drawLine(bl, y, br, y, stroke("#8aa0c8", 2, 0.7))
    c.drawRect(_R((bl + br) / 2 - 40, top, (bl + br) / 2 + 40, bot), fill("#ffffff", 0.06))
    for f in (1, 5, 10, 15, 20, 23, 25, 30, 32, 33):
        text(c, str(f), bl - 40, bot - (f - 0.5) * fh + 14, 38, "#c8d4e8", "bold", "right")
    c.drawPath(oval((bl + br) / 2, top - 30, 140, 30), stroke("#f2f2f2", 5))
    text(c, "H", (bl + br) / 2, top - 16, 38, "#f2f2f2", "bold", "center")
    marks = p.get("marks") or [(33, "HELIPAD - 06:00", RED), (32, "PENTHOUSE", GOLD), (23, "US - 2307", RED)]
    for f, label, col in marks:
        y = bot - (f - 0.5) * fh
        if f == 32 or col == GOLD:
            c.drawRect(_R(bl, y - fh / 2, br, y + fh / 2), fill(GOLD, 0.25))
        c.drawCircle(br - 140, y, 26, fill(col))
        c.drawCircle(br - 140, y, 40, stroke(col, 4, 0.6))
        pe = stroke(col, 4)
        pe.setPathEffect(skia.DashPathEffect.Make([14, 10], 0))
        c.drawLine(br - 100, y, br + 120, y, pe)
        floors = {m[0] for m in marks}
        dy = -30 if f - 1 in floors else (30 if f + 1 in floors else 0)
        text(c, label, br + 140, y + 18 + dy, 50, "#f2f2f2", "bold")
    if p.get("route", True):
        path = skia.Path()
        y0 = bot - 22.5 * fh
        path.moveTo(br - 60, y0)
        y = y0
        k = 0
        while y > bot - 32.5 * fh:
            y -= fh * 1.4
            path.lineTo(br - (0 if k % 2 else 110), y)
            k += 1
        path.lineTo(br - 150, bot - 32.5 * fh)
        c.drawPath(path, stroke("#f2b840", 9))
    if p.get("notes"):
        for k in range(3):
            x, y = 1560 + k * 110, bot - 27 * fh - k * 40
            c.drawCircle(x, y, 22, fill(GOLD))
            c.drawLine(x + 20, y, x + 20, y - 110, stroke(GOLD, 8))
            c.drawLine(x + 20, y - 110, x + 70, y - 90, stroke(GOLD, 12))
        c.drawCircle(1500, bot - 22.6 * fh, 120, stroke(GOLD, 10, 0.6))
    return s.makeImageSnapshot()


# =================================================================== water bottles
def _bottle(c, x, base, w, h, cap="#2a6ac8") -> None:
    c.drawPath(rrect(x - w / 2, base - h, x + w / 2, base, w * 0.3), fill("#b8c8d8", 0.92))
    c.drawPath(rrect(x - w / 2, base - h, x + w / 2, base, w * 0.3), stroke("#e8eef4", 4, 0.7))
    c.drawRect(_R(x - w / 2, base - h * 0.62, x + w / 2, base - h * 0.44), fill("#4a8ac8"))
    c.drawPath(rrect(x - w * 0.22, base - h - w * 0.4, x + w * 0.22, base - h + 6, 8), fill(cap))


def ins_water_shelf_48(p, size):
    """Fridge/cupboard packed with 48 water bottles in 4 rows of 12."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), fill("#2a1e14"))
    c.drawRect(_R(720, 0, 2620, LH), fill("#2e3036"))
    c.drawRect(_R(760, 30, 2580, 2110), _lin((0, 30), (0, 2110), ["#4a4e58", "#3a3e46"]))
    for row in range(4):
        base = 540 + row * 500
        c.drawRect(_R(760, base, 2580, base + 16), fill("#8a8e96"))
        for k in range(12):
            _bottle(c, 860 + k * 152, base, 104, 400)
    _vignette(c, 0.55)
    return s.makeImageSnapshot()


def ins_water_three_mug(p, size):
    """Three water bottles and a mug on a dark counter (rationing)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, 1100), fill("#3e3834"))
    c.drawRect(_R(0, 1100, LW, LH), _lin((0, 1100), (0, LH), ["#2e2e34", "#1e1e22"]))
    for k in range(3):
        _bottle(c, 620 + k * 260, 1120, 200, 720)
    c.drawPath(rrect(2950, 760, 3350, 1120, 40), fill("#d8d4cc"))
    c.drawArc(_R(3260, 820, 3500, 1060), 270, 180, False, stroke("#d8d4cc", 40))
    c.drawPath(oval(3150, 780, 190, 30), fill("#6a5a4a"))
    _vignette(c, 0.5)
    return s.makeImageSnapshot()


# =================================================================== elevator shaft
def ins_elevator_shaft_red(p, size):
    """Looking down an elevator shaft: nested receding frames, glowing red bottom, floor numbers fading down."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), fill("#2a2222"))
    for y in range(200, 2000, 110):
        c.drawLine(300, y, 1500, y, stroke("#1a1414", 8))
        c.drawLine(2340, y, 3540, y, stroke("#1a1414", 8))
        c.drawLine(300, y + 4, 420, y + 4, stroke("#b08a50", 4))
    cx, cy = LW / 2, 1100
    for k in range(9):
        w = 840 * (0.82 ** k)
        h = 1300 * (0.82 ** k)
        col = shade("#3a2a2a", 0.05 - k * 0.02)
        c.drawRect(_R(cx - w / 2, cy - h / 2 + k * 30, cx + w / 2, cy + h / 2), fill(col))
        c.drawRect(_R(cx - w / 2, cy - h / 2 + k * 30, cx + w / 2, cy + h / 2), stroke("#140c0c", 6))
    glow = _rad(cx, cy + 250, 380, [("#e02a20", 0.7), ("#e02a20", 0.0)])
    c.drawRect(_R(0, 0, LW, LH), glow)
    for k, n in enumerate(p.get("floors", ["23", "22", "21", "20"])):
        size_ = 220 * (0.72 ** k)
        text(c, n, cx, 330 + k * 230 * (0.8 ** k), size_, "#c8302a", "bold", "center", a=0.8 * (0.7 ** k))
    rng = random.Random(4)
    for _ in range(40):
        c.drawCircle(rng.uniform(0, LW), rng.uniform(0, LH), rng.uniform(3, 7), fill("#ffffff", 0.3))
    _vignette(c, 0.6)
    return s.makeImageSnapshot()


# =================================================================== walkie-talkie
def ins_walkie_talkie(p, size):
    """Handheld two-way radio standing on a dark surface, green screen and red LED."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), _rad(LW / 2, LH / 2, LW * 0.6, ["#1e2638", "#0a0e18"]))
    cx = 2500
    c.drawRect(_R(cx + 120, 300, cx + 160, 700), fill("#1a1a1e"))
    c.drawPath(rrect(cx - 220, 640, cx + 220, 1880, 60), fill("#26282e"))
    c.drawPath(rrect(cx - 160, 720, cx + 160, 980, 20), fill("#1a1c20"))
    for k in range(6):
        c.drawLine(cx - 130, 760 + k * 36, cx + 130, 760 + k * 36, stroke("#3a3c42", 8))
    c.drawPath(rrect(cx - 140, 1040, cx + 140, 1200, 14), fill("#3ac86a"))
    text(c, p.get("channel", "CH 3"), cx, 1150, 70, "#0e2a16", "bold", "center")
    c.drawCircle(cx + 100, 700, 22, fill("#e8402e"))
    for k in range(3):
        for j in range(3):
            c.drawCircle(cx - 100 + j * 100, 1300 + k * 120, 34, fill("#3a3c42"))
    _vignette(c, 0.6)
    return s.makeImageSnapshot()


# =================================================================== sink + blood
def ins_sink_blood_swirl(p, size):
    """Steel sink from above, tap running, red streaks swirling into the drain."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), fill("#5a5450"))
    for x in range(0, int(LW), 480):
        c.drawLine(x, 0, x, 520, stroke("#4a4440", 6))
    c.drawLine(0, 260, LW, 260, stroke("#4a4440", 6))
    c.drawPath(rrect(420, 620, 3420, LH + 200, 80), fill("#b8bcc2"))
    c.drawPath(rrect(560, 720, 3280, LH + 200, 60), _lin((0, 720), (0, LH), ["#7a7e86", "#5a5e66"]))
    c.drawLine(700, 820, 3140, 820, stroke("#c8ccd2", 6))
    cx, cy = 1920, 1820
    for k, r in enumerate((620, 470, 330, 210)):
        c.drawPath(oval(cx, cy, r, r * 0.28), stroke(RED, 22 - k * 3, 0.6 - k * 0.08))
    c.drawPath(oval(cx, cy, 200, 56), fill("#1e1416"))
    c.drawPath(oval(cx, cy, 140, 36), fill("#0a0606"))
    c.drawPath(rrect(1850, 0, 2050, 400, 80), fill("#d8dce2"))
    c.drawPath(rrect(1850, 300, 2350, 420, 50), fill("#d8dce2"))
    c.drawRect(_R(2240, 400, 2340, 460), fill("#a8acb4"))
    pe = stroke("#d8e8f4", 18, 0.8)
    pe.setPathEffect(skia.DashPathEffect.Make([120, 40], 0))
    c.drawLine(2290, 460, 2290, 1780, pe)
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


# =================================================================== ring on table
def ins_wedding_ring_table(p, size):
    """A plain gold ring left on the corner of a dark table; blurred condo room behind."""
    s, c = _begin(size)
    _scene_bg(c, "can_ho_2307", "indoor", sigma=26, dim=0.25)
    c.drawPath(poly([(0, 1060), (2960, 960), (3460, LH), (0, LH)]), fill("#26262c"))
    c.drawPath(poly([(0, 1060), (2960, 960), (2980, 1000), (0, 1100)]), fill("#3a3a42"))
    c.drawPath(oval(1180, 1430, 380, 150), fill("#000000", 0.35))
    c.drawPath(oval(1160, 1380, 380, 150), stroke(GOLD, 46))
    c.drawArc(_R(820, 1250, 1500, 1520), 200, 80, False, stroke("#fff0b0", 12, 0.8))
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


# =================================================================== blue scarf
def _scarf(c, cx, cy, w, h) -> None:
    c.drawPath(oval(cx, cy + h * 0.45, w * 0.55, h * 0.18), fill("#000000", 0.25))
    p = skia.Path()
    p.moveTo(cx - w / 2, cy + h * 0.3)
    for k in range(5):
        x = cx - w / 2 + (k + 0.5) * w / 5
        p.quadTo(x - w / 10, cy - h * 0.5 - (k % 2) * h * 0.2, x + w / 10, cy + h * 0.3 - (k % 2) * h * 0.1)
    p.lineTo(cx + w / 2, cy + h * 0.45)
    p.lineTo(cx - w / 2, cy + h * 0.45)
    p.close()
    c.drawPath(p, fill("#2a6ac0"))
    c.drawPath(p, stroke("#1a4a90", 8))
    pe = stroke("#e8c040", 7)
    pe.setPathEffect(skia.DashPathEffect.Make([30, 18], 0))
    c.drawLine(cx - w * 0.36, cy + h * 0.1, cx + w * 0.36, cy + h * 0.15, pe)
    c.drawArc(_R(cx - w * 0.4, cy - h * 0.4, cx + w * 0.1, cy + h * 0.2), 200, 120, False, stroke("#e8c040", 6))


def ins_scarf_on_bed(p, size):
    """Blue scarf with yellow stitching lying on a made bed."""
    s, c = _begin(size)
    _scene_bg(c, "phong_ngu_anh_cuoi", "indoor")
    c.drawRect(_R(0, 0, LW, LH), fill("#000000", 0.05))
    _scarf(c, 2150, 1230, 560, 220)
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


def ins_scarf_at_door(p, size):
    """Blue scarf dropped on the carpet in front of an apartment door (door blurred)."""
    s, c = _begin(size)
    _scene_bg(c, "hanh_lang_cua_2307", "indoor", sigma=18)
    _scarf(c, 1980, 2020, 900, 260)
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


# =================================================================== keys
def ins_key_in_lock(p, size):
    """Close-up of a lever handle and keyhole on a wooden door, a hand turning a brass key."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), fill("#4a3424"))
    for x in range(0, int(LW), 140):
        c.drawLine(x, 0, x, LH, stroke("#3e2a1c", 4))
    c.drawRect(_R(3240, 0, 3300, LH), fill("#2e2016"))
    c.drawPath(rrect(2480, 600, 2800, 1300, 40), fill("#a8acb4"))
    c.drawPath(rrect(2500, 620, 2780, 1280, 30), fill("#c8ccd2"))
    c.drawCircle(2640, 800, 90, fill("#d0d4da"))
    c.drawPath(rrect(1820, 740, 2660, 860, 60), fill("#d8dce2"))
    c.drawLine(1860, 770, 2600, 770, stroke("#ffffff", 8, 0.7))
    c.drawCircle(2640, 1100, 90, fill(GOLD))
    c.drawPath(rrect(2626, 1040, 2654, 1160, 10), fill("#2a2010"))
    c.save()
    c.rotate(30, 2660, 1110)
    c.drawPath(rrect(2660, 1090, 2920, 1130, 10), fill("#d8b048"))
    c.restore()
    _hand(c, 2980, 1260, 1.0, ang=-12, sleeve="#2a2a30")
    _vignette(c, 0.5)
    return s.makeImageSnapshot()


def ins_spare_key_hand(p, size):
    """Hand in a black sleeve holding up a brass spare key; door blurred behind."""
    s, c = _begin(size)
    _scene_bg(c, "hanh_lang_cua_2307", "indoor", sigma=24, dim=0.2)
    c.save()
    c.rotate(-10, 1300, 1100)
    c.drawPath(rrect(780, 1060, 1300, 1120, 16), fill(GOLD))
    c.drawPath(poly([(780, 1060), (740, 1120), (800, 1120)]), fill(GOLD))
    for k in range(4):
        c.drawRect(_R(860 + k * 70, 1120, 890 + k * 70, 1150 + (k % 2) * 20), fill(GOLD))
    c.restore()
    _hand(c, 1300, 1080, 1.4, sleeve="#1a1a1e")
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


# =================================================================== peephole
def ins_peephole_corridor(p, size):
    """Fisheye view through a door peephole: round frame, empty corridor (red at night with tod=red)."""
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), fill("#050505"))
    c.save()
    path = skia.Path()
    path.addCircle(LW / 2, LH / 2, 1000)
    c.clipPath(path, skia.ClipOp.kIntersect, True)
    c.save()
    c.translate(LW / 2, LH / 2)
    c.scale(0.62, 0.62)
    c.translate(-LW / 2, -LH / 2 + 80)
    _scene_bg(c, "hanh_lang_tang_23", p.get("tod", "indoor"))
    c.restore()
    c.drawRect(_R(0, 0, LW, LH), _rad(LW / 2, LH / 2, 1000, [("#000000", 0.0), ("#000000", 0.0), ("#000000", 0.75)],
                                       [0, 0.7, 1]))
    c.restore()
    c.drawCircle(LW / 2, LH / 2, 1000, stroke("#3a3430", 36))
    return s.makeImageSnapshot()


# =================================================================== camera viewfinder
def ins_camera_viewfinder_hall(p, size):
    """DSLR viewfinder HUD (AF-C RAW, 1/250 F2.8 ISO 6400, shot counter) over the wedding hall."""
    s, c = _begin(size)
    _scene_bg(c, "sanh_tiec_cuoi", p.get("tod", "night"), sigma=float(p.get("blur", 6)))
    c.drawRect(_R(0, 0, LW, LH), fill("#000000", 0.1))
    for x0, y0, sx, sy in ((70, 100, 1, 1), (LW - 70, 100, -1, 1), (70, LH - 100, 1, -1), (LW - 70, LH - 100, -1, -1)):
        c.drawLine(x0, y0, x0 + sx * 150, y0, stroke("#ffffff", 8))
        c.drawLine(x0, y0, x0, y0 + sy * 150, stroke("#ffffff", 8))
    for k in (1, 2):
        c.drawLine(LW * k / 3, 100, LW * k / 3, LH - 100, stroke("#ffffff", 2, 0.4))
        c.drawLine(70, LH * k / 3, LW - 70, LH * k / 3, stroke("#ffffff", 2, 0.4))
    fx, fy = 330, 760
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        c.drawLine(fx + sx * 160, fy + sy * 160, fx + sx * 100, fy + sy * 160, stroke("#ffffff", 6))
        c.drawLine(fx + sx * 160, fy + sy * 160, fx + sx * 160, fy + sy * 100, stroke("#ffffff", 6))
    c.drawCircle(150, 200, 22, fill("#e8302a"))
    text(c, "AF-C - RAW", 200, 222, 60, "#ffffff", "bold")
    text(c, str(p.get("count", 301)), LW - 130, 222, 60, "#ffffff", "bold", "right")
    for k in range(4):
        c.drawRect(_R(LW - 560 + k * 60, 170, LW - 520 + k * 60, 230), fill("#ffffff") if k < 3 else stroke("#ffffff", 5))
    text(c, p.get("exposure", "1/250    F2.8    ISO 6400"), 130, LH - 180, 60, "#ffffff", "bold")
    c.drawLine(760, LH - 160, 3080, LH - 160, stroke("#ffffff", 4, 0.8))
    for k in range(9):
        c.drawLine(760 + k * 290, LH - 190, 760 + k * 290, LH - 130, stroke("#ffffff", 4, 0.8))
    return s.makeImageSnapshot()


# =================================================================== framed wedding photo
def ins_framed_wedding_photo(p, size):
    """Framed wedding photo of a couple (silhouette style) on a warm wall."""
    from .locgen_batch9 import _wedding_frame
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH), _lin((0, 0), (0, LH), ["#d8c8ac", "#b8a88c"]))
    c.drawPath(rrect(980, 300, 2900, 1820, 10), fill("#000000", 0.25))
    _wedding_frame(c, 940, 250, 2860, 1770)
    _vignette(c, 0.45)
    return s.makeImageSnapshot()


# =================================================================== registration
INSERTS = {
    "tower_cross_section": ins_tower_cross_section,
    "tower_cross_section_sound_below": _with(ins_tower_cross_section, route=False, notes=True,
                                             marks=[(24, "2407 - MY ROOM", GOLD), (23, "2307 - ROOM BELOW", RED)]),
    "water_shelf_48": ins_water_shelf_48,
    "water_three_bottles_mug": ins_water_three_mug,
    "elevator_shaft_red": ins_elevator_shaft_red,
    "walkie_talkie": ins_walkie_talkie,
    "phone_lock_take_care": _phone("lock", {"time": "18:52", "date": "Saturday, June 14", "bg": "dark_vignette",
                                            "notification": {"app": "Messages", "sender": "P.", "text": "Take care, love",
                                                             "when": "now"}}),
    "phone_calling_wife": _phone("call", {"contact": "P.", "call_status": "Calling...", "time": "20:05",
                                          "bg": "blur_location"}),
    "sink_blood_swirl": ins_sink_blood_swirl,
    "wedding_ring_table": ins_wedding_ring_table,
    "scarf_on_bed": ins_scarf_on_bed,
    "scarf_at_door": ins_scarf_at_door,
    "key_in_door_lock": ins_key_in_lock,
    "spare_key_hand": ins_spare_key_hand,
    "peephole_corridor": ins_peephole_corridor,
    "peephole_corridor_red": _with(ins_peephole_corridor, tod="red"),
    "camera_viewfinder_wedding": ins_camera_viewfinder_hall,
    "camera_viewfinder_wedding_red": _with(ins_camera_viewfinder_hall, tod="red", count=302, blur=0,
                                           exposure="1/1000    F2.8    ISO 12800"),
    "framed_wedding_photo": ins_framed_wedding_photo,
}

TAGS = {
    "tower_cross_section": ["building", "cross-section", "33 floors", "helipad", "penthouse", "floor 23", "route", "map"],
    "tower_cross_section_sound_below": ["building", "cross-section", "room below", "music", "sound", "floor 23"],
    "water_shelf_48": ["water", "bottles", "48 bottles", "supplies", "stockpile", "fridge"],
    "water_three_bottles_mug": ["water", "three bottles", "running out", "rationing", "mug"],
    "elevator_shaft_red": ["elevator shaft", "falling", "floors", "red", "drop", "abyss"],
    "walkie_talkie": ["radio", "walkie-talkie", "rescue", "broadcast", "channel"],
    "phone_lock_take_care": ["phone", "lock screen", "message", "take care", "wife", "love"],
    "phone_calling_wife": ["phone", "calling", "outgoing call", "wife", "dialing"],
    "sink_blood_swirl": ["sink", "blood", "washing hands", "drain", "tap", "hiding a wound"],
    "wedding_ring_table": ["ring", "wedding ring", "table", "taken off", "divorce", "betrayal"],
    "scarf_on_bed": ["scarf", "blue scarf", "bed", "evidence", "affair"],
    "scarf_at_door": ["scarf", "blue scarf", "door", "floor", "left behind"],
    "key_in_door_lock": ["key", "door lock", "unlocking", "handle", "opening door"],
    "spare_key_hand": ["key", "spare key", "hand", "room key"],
    "peephole_corridor": ["peephole", "fisheye", "corridor", "door viewer", "looking out"],
    "peephole_corridor_red": ["peephole", "fisheye", "corridor", "red light", "emergency"],
    "camera_viewfinder_wedding": ["camera", "viewfinder", "photographer", "wedding", "shooting"],
    "camera_viewfinder_wedding_red": ["camera", "viewfinder", "wedding", "chaos", "outbreak", "burst shots"],
    "framed_wedding_photo": ["wedding photo", "photo frame", "couple", "marriage", "wall"],
}

PROPS = {k: [k] for k in INSERTS}
PROPS.update({
    "tower_cross_section": ["building_diagram", "floor_map"],
    "water_shelf_48": ["water_bottles", "water_supply"],
    "walkie_talkie": ["radio", "two_way_radio"],
    "wedding_ring_table": ["wedding_ring", "ring"],
    "scarf_on_bed": ["blue_scarf", "scarf"],
    "spare_key_hand": ["spare_key"],
    "key_in_door_lock": ["door_key", "unlock_door"],
    "peephole_corridor": ["peephole", "door_viewer"],
    "camera_viewfinder_wedding": ["camera_viewfinder", "viewfinder"],
    "framed_wedding_photo": ["wedding_photo", "wedding_portrait"],
})
