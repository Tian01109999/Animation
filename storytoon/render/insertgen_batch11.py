"""Batch-11 inserts (provenance 'procedural_library'): close-ups for a mountain-village folk-horror story.

  mountain_god_statue    carved wooden mountain-god statue on the shrine altar, incense smoke, two oil lamps
  incense_bowl_close     porcelain incense bowl with three burning sticks and curling smoke, dark altar
  white_incense_pellets  a small dish of white incense pellets, one smouldering with pale smoke (hallucinogenic)
  rope_tied_wrists       two crossed wrists bound tight with coarse rope
  black_cloth_shoes      a pair of black cloth shoes left neatly on a wooden doorstep at night
  knife_on_table         kitchen knife on a worn wooden table beside a cutting board
  cigarettes_lighter     plain cigarette pack, plastic lighter with a flame, cigarette in an ashtray, smoke
  wedding_dress          white wedding dress hanging alone in an old wooden wardrobe, dim light

No baked text. Pure ASCII source. Loaded by insertgen like batches 2-10.
"""
from __future__ import annotations

import math
import random

import skia

from .insertgen_batch2 import LH, LW, _begin, _blurred, _vignette, _wood_top
from .skutil import color, fill, oval, rrect, shade, stroke


def _R(l, t, r, b) -> skia.Rect:
    return skia.Rect.MakeLTRB(l, t, r, b)


def _lin(p0, p1, cols, pos=None) -> skia.Paint:
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
        [skia.Point(*p0), skia.Point(*p1)], [color(c) if isinstance(c, str) else color(*c) for c in cols], pos))


def _glow(c, x, y, r, col, a) -> None:
    p = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
        skia.Point(x, y), r, [color(col, a), color(col, 0)], None))
    p.setBlendMode(skia.BlendMode.kScreen)
    c.drawCircle(x, y, r, p)


def _smoke(c, x, y, h, w, a=0.35, seed=1) -> None:
    rng = random.Random(seed)
    for k in range(3):
        p = skia.Path()
        p.moveTo(x, y)
        dx = rng.uniform(-0.2, 0.2) * h
        p.cubicTo(x + h * 0.2 + dx, y - h * 0.3, x - h * 0.25 + dx, y - h * 0.6, x + h * 0.1 + dx, y - h)
        pt = stroke("#e6e4de", w * (1 - k * 0.25), a * (1 - k * 0.3))
        pt.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, w * 0.5))
        c.drawPath(p, pt)


def _dark_bg(c, top="#1a0f0a", bottom="#3a2216") -> None:
    c.drawRect(_R(0, 0, LW, LH), _lin((0, 0), (0, LH), [top, bottom]))


def _altar_wood(c, y, col="#5a2a18") -> None:
    c.drawRect(_R(0, y, LW, LH), _lin((0, y), (0, LH), [shade(col, 0.15), shade(col, -0.35)]))
    c.drawRect(_R(0, y, LW, y + 14), fill(shade(col, 0.35)))


def _oil_lamp(c, x, base, s) -> None:
    c.drawPath(oval(x, base - 10 * s, 90 * s, 22 * s), fill("#6a5a3a"))
    glass = skia.Path()
    glass.moveTo(x - 40 * s, base - 20 * s)
    glass.cubicTo(x - 90 * s, base - 120 * s, x - 30 * s, base - 200 * s, x - 26 * s, base - 300 * s)
    glass.lineTo(x + 26 * s, base - 300 * s)
    glass.cubicTo(x + 30 * s, base - 200 * s, x + 90 * s, base - 120 * s, x + 40 * s, base - 20 * s)
    glass.close()
    c.drawPath(glass, fill("#b8d0d4", 0.35))
    c.drawPath(glass, stroke("#e8f0f0", 4 * s, 0.6))
    c.drawPath(oval(x, base - 190 * s, 14 * s, 36 * s), fill("#ffd070"))
    _glow(c, x, base - 190 * s, 420 * s, "#ffb050", 0.6)


# =================================================================== inserts
def ins_mountain_god_statue(p, size):
    from . import locgen  # noqa: F401  (load locgen first: locgen_batch11 imports locgen back)
    from .locgen_batch11 import draw_mountain_god
    s, c = _begin(size)
    _dark_bg(c, "#120a07", "#2a170f")
    for x in (420, LW - 420):                                                   # red banners
        c.drawRect(_R(x - 150, 0, x + 150, LH * 0.7), fill("#6a1a14"))
        c.drawRect(_R(x - 150, 0, x + 150, 50), fill("#a8843a"))
    _glow(c, LW * 0.5, LH * 0.5, 1300, "#ff8a3a", 0.22)
    draw_mountain_god(c, LW * 0.5, LH * 0.86, 1.55, lit=True)
    _altar_wood(c, LH * 0.86)
    for x in (LW * 0.24, LW * 0.76):
        _oil_lamp(c, x, LH * 0.93, 1.6)
    _smoke(c, LW * 0.5, LH * 0.86, 900, 26, 0.25, seed=3)
    _vignette(c, 0.6)
    return s.makeImageSnapshot()


def ins_incense_bowl_close(p, size):
    s, c = _begin(size)
    _dark_bg(c, "#140c08", "#30190e")
    _glow(c, LW * 0.5, LH * 0.35, 900, "#ff7a3a", 0.25)
    cx, base = LW * 0.5, LH * 0.9
    _altar_wood(c, base - 10)
    w, h = 1100, 640
    c.drawPath(oval(cx, base, w * 0.55, 40), _blurred("#000000", 0.5, 30))
    body = skia.Path()
    body.moveTo(cx - w / 2, base - h)
    body.cubicTo(cx - w / 2, base - h * 0.15, cx - w * 0.3, base, cx, base)
    body.cubicTo(cx + w * 0.3, base, cx + w / 2, base - h * 0.15, cx + w / 2, base - h)
    body.close()
    c.drawPath(body, _lin((cx - w / 2, 0), (cx + w / 2, 0), ["#a8aeb6", "#f2f2ee", "#9aa0a8"], [0, 0.4, 1]))
    for k in range(3):                                                          # blue glaze bands
        y = base - h * (0.3 + k * 0.17)
        c.drawLine(cx - w * 0.42, y, cx + w * 0.42, y, stroke("#2f5296", 14, 0.75))
    c.drawPath(oval(cx, base - h, w / 2, 70), fill("#d8d4c8"))
    c.drawPath(oval(cx, base - h + 8, w / 2 - 30, 52), fill("#7a6a54"))           # ash
    rng = random.Random(5)
    for _ in range(40):                                                         # old burnt stubs
        x = cx + rng.uniform(-w * 0.4, w * 0.4)
        c.drawLine(x, base - h + 10, x + rng.uniform(-14, 14), base - h - rng.uniform(30, 90), stroke("#b8503a", 7, 0.7))
    for dx in (-110, 0, 110):
        x0, y0 = cx + dx, base - h
        x1, y1 = cx + dx * 1.6, base - h - 820
        c.drawLine(x0, y0, x1, y1, stroke("#c4603e", 16))
        c.drawCircle(x1, y1, 16, fill("#ff4a1a"))
        _glow(c, x1, y1, 90, "#ff6a2a", 0.8)
        _smoke(c, x1, y1 - 10, 700, 14, 0.35, seed=int(dx) + 50)
    _vignette(c, 0.55)
    return s.makeImageSnapshot()


def ins_white_incense_pellets(p, size):
    s, c = _begin(size)
    _wood_top(c, "#5a3a24")
    c.drawRect(_R(0, 0, LW, LH), fill("#000000", 0.35))
    cx, cy, r = LW * 0.5, LH * 0.56, 620
    c.drawCircle(cx + 20, cy + 30, r * 1.02, _blurred("#000000", 0.45, 40))
    c.drawCircle(cx, cy, r, fill("#8a2a20"))                                    # red lacquer dish
    c.drawCircle(cx, cy, r * 0.86, fill("#a83a2c"))
    c.drawCircle(cx, cy, r * 0.86, stroke("#d8a850", 10, 0.8))
    rng = random.Random(11)
    pts = []
    while len(pts) < 26:
        a, d = rng.uniform(0, math.tau), rng.uniform(0, r * 0.62)
        x, y = cx + math.cos(a) * d, cy + math.sin(a) * d
        if all(math.hypot(x - qx, y - qy) > 110 for qx, qy in pts):
            pts.append((x, y))
    for x, y in pts:                                                            # white pellets
        c.drawCircle(x + 8, y + 12, 52, _blurred("#000000", 0.35, 10))
        c.drawCircle(x, y, 52, skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
            skia.Point(x - 16, y - 18), 70, [color("#ffffff"), color("#d8d6cc")], None)))
    sx, sy = pts[0]
    c.drawCircle(sx, sy, 22, fill("#ff6a2a"))                                   # one smouldering
    _glow(c, sx, sy, 140, "#ff7a3a", 0.7)
    _smoke(c, sx, sy - 30, 1300, 30, 0.45, seed=12)
    _vignette(c, 0.6)
    return s.makeImageSnapshot()


def _forearm(c, x0, y0, x1, y1, w, skin) -> None:
    p = stroke(skin, w)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    c.drawLine(x0, y0, x1, y1, p)
    c.drawLine(x0, y0 - w * 0.25, x1, y1 - w * 0.25, stroke(shade(skin, 0.12), w * 0.3, 0.5))


def ins_rope_tied_wrists(p, size):
    s, c = _begin(size)
    _dark_bg(c, "#1c1814", "#2e2620")
    skin = p.get("skin", "#d9a882")
    w = 440
    # two forearms coming up from the bottom edge, crossing at the wrists (sleeves at the frame edge)
    _forearm(c, LW * 0.24, LH * 1.2, LW * 0.6, LH * 0.4, w, skin)
    _forearm(c, LW * 0.76, LH * 1.2, LW * 0.4, LH * 0.4, w, shade(skin, -0.06))
    for x0, col in ((LW * 0.24, "#3a4a6a"), (LW * 0.76, "#34445e")):            # sleeves
        c.drawPath(oval(x0, LH * 1.02, 330, 260), fill(col))
    for hx, hy, sgn in ((LW * 0.62, LH * 0.36, 1), (LW * 0.38, LH * 0.36, -1)):  # fists
        c.drawPath(oval(hx + sgn * 40, hy - 20, 190, 160), fill(skin))
        for k in range(3):
            c.drawLine(hx + sgn * (40 + k * 50), hy - 120, hx + sgn * (60 + k * 50), hy + 60, stroke(shade(skin, -0.2), 6, 0.6))
    cx, cy = LW * 0.5, LH * 0.56                                                # rope wraps at the cross
    rope = "#b08a52"
    for k in range(5):
        a = -25 + k * 12
        c.save()
        c.rotate(a, cx, cy)
        c.drawPath(rrect(cx - 360, cy - 34 + (k - 2) * 46, cx + 360, cy + 34 + (k - 2) * 46, 34), fill(shade(rope, (k % 2) * 0.08)))
        for j in range(16):
            x = cx - 340 + j * 45
            c.drawLine(x, cy - 30 + (k - 2) * 46, x + 22, cy + 30 + (k - 2) * 46, stroke(shade(rope, -0.3), 5, 0.7))
        c.restore()
    c.drawPath(oval(cx, cy + 40, 90, 70), fill(shade(rope, -0.1)))              # knot
    tail = skia.Path()
    tail.moveTo(cx + 40, cy + 80)
    tail.cubicTo(cx + 120, cy + 300, cx - 60, cy + 500, cx + 40, LH)
    c.drawPath(tail, stroke(rope, 56))
    for k in range(6):                                                          # red marks
        c.drawLine(cx - 420 + k * 30, cy + 140 + k * 8, cx - 360 + k * 30, cy + 150 + k * 8, stroke("#b0403a", 6, 0.5))
    _vignette(c, 0.6)
    return s.makeImageSnapshot()


def ins_black_cloth_shoes(p, size):
    s, c = _begin(size)
    c.drawRect(_R(0, 0, LW, LH * 0.55), _lin((0, 0), (0, LH * 0.55), ["#0a0d16", "#1a1e2a"]))  # dark doorway
    c.drawRect(_R(LW * 0.3, 0, LW * 0.7, LH * 0.55), fill("#05070c"))
    wood = "#5a4634"
    c.drawRect(_R(0, LH * 0.55, LW, LH), _lin((0, LH * 0.55), (0, LH), [shade(wood, 0.1), shade(wood, -0.4)]))
    for y in (LH * 0.62, LH * 0.74, LH * 0.88):
        c.drawLine(0, y, LW, y, stroke(shade(wood, -0.35), 8))
    _glow(c, LW * 0.5, LH * 0.25, 900, "#9ab0d8", 0.12)                         # moonlight
    for k, x in enumerate((LW * 0.4, LW * 0.6)):
        L, h, base = 900, 300, LH * 0.82 - k * 10
        c.drawPath(oval(x, base + 10, L * 0.5, 30), _blurred("#000000", 0.5, 20))
        c.drawPath(rrect(x - L / 2, base - 50, x + L / 2, base, 24), fill("#ece8dc"))   # white sole
        up = skia.Path()
        up.moveTo(x - L / 2, base - 50)
        up.cubicTo(x - L / 2, base - h, x + L * 0.1, base - h, x + L * 0.3, base - h * 0.55)
        up.cubicTo(x + L * 0.45, base - h * 0.4, x + L / 2, base - h * 0.3, x + L / 2, base - 50)
        up.close()
        c.drawPath(up, _lin((0, base - h), (0, base), ["#2c2c32", "#141418"]))
        c.drawPath(oval(x - L * 0.18, base - h * 0.84, L * 0.2, 34), fill("#060608"))
        c.drawLine(x - L * 0.05, base - h * 0.82, x + L * 0.28, base - h * 0.52, stroke("#3a3a42", 8, 0.8))
        for j in range(12):                                                     # stitching
            t = j / 12
            c.drawCircle(x - L * 0.45 + t * L * 0.9, base - 62, 4, fill("#5a5a62"))
    _vignette(c, 0.65)
    return s.makeImageSnapshot()


def ins_knife_on_table(p, size):
    s, c = _begin(size)
    _wood_top(c, "#7a5234")
    c.drawPath(rrect(LW * 0.08, LH * 0.18, LW * 0.5, LH * 0.82, 60), fill("#c8a070"))   # cutting board
    c.drawPath(rrect(LW * 0.08, LH * 0.18, LW * 0.5, LH * 0.82, 60), stroke("#9a7448", 10))
    c.save()
    c.rotate(-14, LW * 0.5, LH * 0.5)
    L, y = 2600, LH * 0.5
    x0 = LW * 0.5 - L * 0.5
    c.drawPath(rrect(x0, y - 70, x0 + L * 0.34, y + 70, 30), _blurred("#000000", 0.35, 20))
    c.drawPath(rrect(x0, y - 80, x0 + L * 0.34, y + 80, 34), fill("#3a2416"))   # handle
    for k in range(3):
        c.drawCircle(x0 + 160 + k * 230, y, 22, fill("#d8d8d8"))
    blade = skia.Path()
    blade.moveTo(x0 + L * 0.34, y - 130)
    blade.lineTo(x0 + L * 0.8, y - 130)
    blade.quadTo(x0 + L, y - 80, x0 + L * 0.98, y + 40)
    blade.lineTo(x0 + L * 0.34, y + 130)
    blade.close()
    c.drawPath(blade, _lin((0, y - 130), (0, y + 130), ["#f2f4f6", "#b8c0c8", "#7a828a"], [0, 0.6, 1]))
    c.drawLine(x0 + L * 0.36, y + 110, x0 + L * 0.95, y + 30, stroke("#ffffff", 10, 0.8))
    c.restore()
    _vignette(c, 0.5)
    return s.makeImageSnapshot()


def ins_cigarettes_lighter(p, size):
    s, c = _begin(size)
    _wood_top(c, "#4a3424")
    c.drawRect(_R(0, 0, LW, LH), fill("#000000", 0.3))
    bx, by, bw, bh = LW * 0.22, LH * 0.62, 620, 900                              # plain pack (no text)
    c.drawPath(rrect(bx - bw / 2 + 20, by - bh + 30, bx + bw / 2 + 20, by + 30, 30), _blurred("#000000", 0.4, 30))
    c.drawPath(rrect(bx - bw / 2, by - bh, bx + bw / 2, by, 26), fill("#ece6d6"))
    c.drawRect(_R(bx - bw / 2, by - bh * 0.6, bx + bw / 2, by - bh * 0.38), fill("#a8302a"))
    for k, dx in enumerate((-150, 0, 150)):
        top = by - bh - 160 - k * 30
        c.drawPath(rrect(bx + dx - 50, top, bx + dx + 50, by - bh + 40, 20), fill("#f4f2ec"))
        c.drawPath(rrect(bx + dx - 50, top, bx + dx + 50, top + 150, 20), fill("#d8a060"))
    lx, ly = LW * 0.52, LH * 0.78                                               # lighter + flame
    c.drawPath(rrect(lx - 130, ly - 640, lx + 130, ly, 46), fill("#2a62a8"))
    c.drawPath(rrect(lx - 130, ly - 760, lx + 130, ly - 620, 20), fill("#b8bcc2"))
    c.drawCircle(lx + 40, ly - 700, 50, fill("#5a5e66"))
    fl = skia.Path()
    fl.moveTo(lx - 20, ly - 780)
    fl.cubicTo(lx - 130, ly - 900, lx - 30, ly - 1100, lx - 10, ly - 1260)
    fl.cubicTo(lx + 60, ly - 1100, lx + 110, ly - 900, lx - 20, ly - 780)
    c.drawPath(fl, fill("#ff9a3a"))
    c.drawPath(oval(lx - 20, ly - 900, 40, 90), fill("#fff0b0"))
    _glow(c, lx - 20, ly - 950, 700, "#ffb050", 0.55)
    ax, ay = LW * 0.8, LH * 0.7                                                 # ashtray + cigarette
    c.drawPath(oval(ax, ay, 420, 150), fill("#8a8e94"))
    c.drawPath(oval(ax, ay - 10, 340, 110), fill("#3a3a40"))
    c.drawLine(ax - 360, ay - 60, ax + 60, ay - 20, stroke("#f4f2ec", 46))
    c.drawLine(ax - 360, ay - 60, ax - 220, ay - 47, stroke("#d8a060", 46))
    c.drawCircle(ax + 70, ay - 20, 26, fill("#ff5a2a"))
    _smoke(c, ax + 70, ay - 40, 1300, 22, 0.35, seed=8)
    _vignette(c, 0.55)
    return s.makeImageSnapshot()


def ins_wedding_dress(p, size):
    s, c = _begin(size)
    wood = "#4a2e1e"
    c.drawRect(_R(0, 0, LW, LH), fill(shade(wood, -0.3)))
    c.drawRect(_R(LW * 0.2, 0, LW * 0.8, LH), fill("#120a06"))                  # wardrobe interior
    for x in (LW * 0.2, LW * 0.8):
        c.drawRect(_R(x - 60, 0, x + 60, LH), fill(wood))
    c.save()                                                                    # open door, left
    c.drawPath(skia.Path().addPoly([skia.Point(0, 0), skia.Point(LW * 0.14, 80), skia.Point(LW * 0.14, LH - 80),
                                    skia.Point(0, LH)], True), fill(shade(wood, 0.08)))
    c.restore()
    c.drawRect(_R(LW * 0.2, 260, LW * 0.8, 290), fill("#8a8e94"))               # rail
    cx = LW * 0.5
    c.drawPath(skia.Path().addPoly([skia.Point(cx - 160, 420), skia.Point(cx, 300), skia.Point(cx + 160, 420)], False),
               stroke("#c8c8c8", 10))
    c.drawLine(cx, 300, cx, 270, stroke("#c8c8c8", 10))
    _glow(c, cx, LH * 0.5, 1100, "#e8e4ff", 0.18)
    dress = skia.Path()                                                         # bodice + full skirt
    dress.moveTo(cx - 190, 420)
    dress.cubicTo(cx - 200, 600, cx - 150, 760, cx - 130, 900)
    dress.cubicTo(cx - 420, 1300, cx - 760, 1800, cx - 820, LH)
    dress.lineTo(cx + 820, LH)
    dress.cubicTo(cx + 760, 1800, cx + 420, 1300, cx + 130, 900)
    dress.cubicTo(cx + 150, 760, cx + 200, 600, cx + 190, 420)
    dress.close()
    c.drawPath(dress, _lin((cx - 800, 0), (cx + 800, 0), ["#c8c6d0", "#fbfaf6", "#e6e4ec", "#b8b6c2"], [0, 0.42, 0.6, 1]))
    for k in range(9):                                                          # skirt folds
        x = cx - 640 + k * 160
        c.drawLine(cx + (k - 4) * 30, 950, x, LH, stroke("#c4c2cc", 10, 0.6))
    c.drawPath(skia.Path().addPoly([skia.Point(cx - 190, 420), skia.Point(cx + 190, 420), skia.Point(cx, 560)], True),
               fill("#efeef0"))
    rng = random.Random(4)
    for _ in range(60):                                                         # lace dots
        c.drawCircle(cx + rng.uniform(-150, 150), rng.uniform(450, 880), 6, fill("#ffffff", 0.7))
    c.drawLine(cx - 140, 900, cx + 140, 900, stroke("#e6dcc8", 26))             # waist sash
    _vignette(c, 0.7)
    return s.makeImageSnapshot()


INSERTS = {
    "mountain_god_statue": ins_mountain_god_statue,
    "incense_bowl_close": ins_incense_bowl_close,
    "white_incense_pellets": ins_white_incense_pellets,
    "rope_tied_wrists": ins_rope_tied_wrists,
    "black_cloth_shoes": ins_black_cloth_shoes,
    "knife_on_table": ins_knife_on_table,
    "cigarettes_lighter": ins_cigarettes_lighter,
    "wedding_dress": ins_wedding_dress,
}
TAGS = {
    "mountain_god_statue": ["tuong than nui", "than nui", "tuong go", "ban tho", "mieu", "mountain god", "wooden statue",
                            "idol", "altar", "shrine", "incense"],
    "incense_bowl_close": ["bat huong", "nhang", "huong", "khoi", "ban tho", "incense bowl", "incense sticks",
                           "smoke", "altar"],
    "white_incense_pellets": ["vien huong trang", "huong", "ao giac", "thuoc me", "white pellets", "incense pellets",
                              "smoulder", "hallucination", "drug"],
    "rope_tied_wrists": ["day thung", "troi tay", "bi troi", "bat coc", "rope", "tied wrists", "bound hands",
                         "kidnapped", "captive"],
    "black_cloth_shoes": ["giay vai den", "doi giay", "bau cua", "dau hieu", "black cloth shoes", "pair of shoes",
                          "doorstep", "omen", "night"],
    "knife_on_table": ["dao", "con dao", "dao bep", "thot", "knife", "kitchen knife", "blade", "cutting board", "weapon"],
    "cigarettes_lighter": ["thuoc la", "bat lua", "gat tan", "hut thuoc", "cigarettes", "lighter", "flame", "ashtray",
                           "smoking"],
    "wedding_dress": ["ao cuoi", "vay cuoi", "co dau", "tu go", "wedding dress", "bride", "bridal gown", "wardrobe"],
}
PROPS = {
    "mountain_god_statue": ["god_statue", "statue", "idol", "altar"],
    "incense_bowl_close": ["incense_bowl", "incense", "incense_sticks"],
    "white_incense_pellets": ["incense_pellets", "white_pellets"],
    "rope_tied_wrists": ["rope", "tied_hands"],
    "black_cloth_shoes": ["cloth_shoes", "black_shoes", "shoes"],
    "knife_on_table": ["kitchen_knife", "knife_table"],
    "cigarettes_lighter": ["cigarettes", "lighter", "cigarettes_lighter"],
    "wedding_dress": ["wedding_dress", "bridal_gown"],
}
SCREENS: dict = {}
