"""Đồ cầm tay vẽ ở tay phải nhân vật: điện thoại, đèn pin (có luồng sáng), đèn dầu (có quầng sáng).

Nguồn: `Action.hold` (động tác phone_call / hold_flashlight / hold_lamp) hoặc `CharacterInShot.prop`
(vd. đi bộ cầm đèn pin: action="walk", prop="flashlight").

Đèn pin và đèn dầu đặt tại điểm cầm của bàn tay (rig.hand_prop_anchor) nhưng luôn THẲNG ĐỨNG / hướng về phía
nhân vật nhìn (không xoay theo cổ tay) nên đúng với mọi tư thế tay. Vẽ trong toạ độ puppet (đã nhân ma trận gốc
của nhân vật, gồm cả lật trái/phải), tỉ lệ theo chiều cao puppet.
"""
from __future__ import annotations

import math

import skia

from .skutil import color, fill, rrect

HELD = ("flashlight", "oil_lamp", "phone")
ALIASES = {"torch": "flashlight", "den_pin": "flashlight", "flash_light": "flashlight", "lamp": "oil_lamp",
           "lantern": "oil_lamp", "kerosene_lamp": "oil_lamp", "den_dau": "oil_lamp", "oil_lantern": "oil_lamp",
           "mobile": "phone", "cellphone": "phone", "smartphone": "phone", "dien_thoai": "phone"}
NAMES_VI = {"flashlight": "đèn pin (có luồng sáng)", "oil_lamp": "đèn dầu (có quầng sáng)", "phone": "điện thoại"}


def resolve(name: str | None) -> str | None:
    if not name:
        return None
    n = str(name).strip().lower().replace(" ", "_").replace("-", "_")
    n = ALIASES.get(n, n)
    return n if n in HELD else None


def grip_point(rig, bm) -> tuple[float, float]:
    """Điểm cầm của tay phải sau khi giải tư thế (toạ độ puppet)."""
    anchor = (rig.hand_prop_anchor or {}).get("point")
    if anchor:
        return bm["hand_r"].mapXY(*anchor)
    wx, wy = rig.bones["hand_r"].pivot
    return bm["hand_r"].mapXY(wx, wy + rig.height * 0.045)


def _beam(c, x, y, length, spread_deg, tilt_deg, w0) -> None:
    """Luồng sáng hình nón từ (x, y) hướng +x, nghiêng xuống tilt_deg; cộng sáng (screen)."""
    c.save()
    c.translate(x, y)
    c.rotate(tilt_deg)
    t = math.tan(math.radians(spread_deg))
    cone = skia.Path()
    cone.moveTo(0, -w0)
    cone.lineTo(length, -length * t - w0)
    cone.lineTo(length, length * t + w0)
    cone.lineTo(0, w0)
    cone.close()
    p = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
        [skia.Point(0, 0), skia.Point(length, 0)], [color("#fff4cc", 0.55), color("#fff4cc", 0.18), color("#fff4cc", 0)],
        [0, 0.55, 1]))
    p.setBlendMode(skia.BlendMode.kScreen)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, w0 * 0.8))
    c.drawPath(cone, p)
    core = skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
        skia.Point(0, 0), w0 * 4, [color("#ffffff", 0.9), color("#fff4cc", 0.4), color("#fff4cc", 0)], [0, 0.3, 1]))
    core.setBlendMode(skia.BlendMode.kScreen)
    c.drawCircle(0, 0, w0 * 4, core)
    c.restore()


def draw_flashlight(c, x, y, H, beam=True) -> None:
    """Đèn pin cầm ngang ở (x, y), đầu đèn hướng +x (phía nhân vật nhìn), hơi chúc xuống."""
    L, r = H * 0.12, H * 0.016
    tilt = 8.0
    c.save()
    c.translate(x, y)
    c.rotate(tilt)
    c.drawPath(rrect(-L * 0.35, -r, L * 0.45, r, r * 0.7), fill("#2a2c32"))                  # thân
    c.drawPath(skia.Path().addPoly([skia.Point(L * 0.43, -r), skia.Point(L * 0.65, -r * 1.6),
                                    skia.Point(L * 0.65, r * 1.6), skia.Point(L * 0.43, r)], True), fill("#9aa0a8"))
    c.drawPath(rrect(L * 0.63, -r * 1.6, L * 0.69, r * 1.6, r * 0.2), fill("#f4f8fa"))         # kính đèn
    c.drawPath(rrect(-L * 0.02, -r * 1.3, L * 0.12, -r * 0.8, r * 0.2), fill("#c8352e"))      # công tắc
    c.drawLine(-L * 0.3, -r * 0.45, L * 0.4, -r * 0.45, skia.Paint(AntiAlias=True, Color=color("#ffffff", 0.22),
                                                                   StrokeWidth=r * 0.3))
    c.restore()
    if beam:
        hx = x + math.cos(math.radians(tilt)) * L * 0.69
        hy = y + math.sin(math.radians(tilt)) * L * 0.69
        _beam(c, hx, hy, H * 1.9, 13.0, tilt + 4.0, r * 1.4)


def draw_oil_lamp(c, x, y, H) -> None:
    """Đèn dầu hột vịt đứng trên lòng bàn tay tại (x, y)."""
    from .furniture import oil_lamp
    c.save()
    c.translate(x, 0)
    oil_lamp(c, y - H * 0.004, H / 1000.0 * 0.95, lit=True)
    c.restore()


def draw_phone(c, rig, base, bm) -> None:
    """Điện thoại thẳng đứng nhô khỏi nắm tay (xoay theo bàn tay)."""
    wx, wy = rig.bones["hand_r"].pivot
    anchor = (rig.hand_prop_anchor or {}).get("point")
    hl = (anchor[1] - wy) * 2 if anchor else rig.height * 0.06
    w, h = rig.height * 0.05, rig.height * 0.105
    cy = wy + hl * 0.95
    c.save()
    c.concat(skia.Matrix.Concat(base, bm["hand_r"]))
    r = skia.Rect.MakeLTRB(wx - w / 2, cy - h * 0.15, wx + w / 2, cy + h * 0.85)
    c.drawRRect(skia.RRect.MakeRectXY(r, w * 0.22, w * 0.22), skia.Paint(AntiAlias=True, Color=color("#1e2230")))
    inner = skia.Rect.MakeLTRB(r.left() + w * 0.1, r.top() + w * 0.12, r.right() - w * 0.1, r.bottom() - w * 0.12)
    c.drawRRect(skia.RRect.MakeRectXY(inner, w * 0.15, w * 0.15), skia.Paint(AntiAlias=True, Color=color("#3a6aa8")))
    c.restore()


def draw_held(c, rig, base: skia.Matrix, pose, kind: str, beam: bool = True) -> None:
    """Vẽ đồ cầm ở tay phải. `base` = ma trận puppet -> canvas (đã gồm camera / lật hướng)."""
    if "hand_r" not in rig.bones or kind not in HELD:
        return
    bm, _ = rig.solve(pose)
    if kind == "phone":
        draw_phone(c, rig, base, bm)
        return
    gx, gy = grip_point(rig, bm)
    c.save()
    c.concat(base)
    if kind == "flashlight":
        draw_flashlight(c, gx, gy, rig.height, beam)
    else:
        draw_oil_lamp(c, gx, gy, rig.height)
    c.restore()
