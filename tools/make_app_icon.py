"""Vẽ icon ứng dụng StoryToon (24 Media) -> desktop/app.ico (+ ảnh xem trước PNG).

    runtime\\venv\\Scripts\\python.exe tools\\make_app_icon.py [--preview out.png]

Thiết kế: ô vuông bo góc nền tối (màu app), dải sọc bảng clapper phim ở trên, chữ "24" lớn và "MEDIA" giãn chữ
màu nhấn xanh lá. Cỡ ≤ 32 px chỉ giữ "24" để còn đọc được. Font Segoe UI (có sẵn trên Windows) chỉ dùng lúc vẽ.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "desktop" / "app.ico"
FONTS = Path("C:/Windows/Fonts")
BG_TOP, BG_BOTTOM = (38, 47, 66), (18, 22, 30)      # gần --panel2 → --bg
ACCENT = (187, 238, 141)                             # --accent
STRIPE = (93, 155, 47)                               # --primary
WHITE = (240, 243, 248)
SIZES = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
SS = 4                                               # vẽ to gấp 4 rồi thu nhỏ cho mịn


def _font(name: str, px: int) -> ImageFont.FreeTypeFont:
    for f in (name, "segoeuib.ttf", "arialbd.ttf"):
        p = FONTS / f
        if p.exists():
            return ImageFont.truetype(str(p), px)
    return ImageFont.load_default()


def _fit(draw: ImageDraw.ImageDraw, text: str, font_name: str, max_w: float, max_h: float, spacing: float = 0):
    px = int(max_h * 1.4)
    while px > 4:
        f = _font(font_name, px)
        l, t, r, b = draw.textbbox((0, 0), text, font=f)
        w = (r - l) + spacing * px * (len(text) - 1)
        if w <= max_w and (b - t) <= max_h:
            return f
        px -= max(1, px // 40)
    return _font(font_name, 4)


def _text(draw, cx, top, text, font, fill, spacing=0.0):
    """Vẽ chữ căn giữa theo cx, mép trên thật của nét chữ tại `top`; spacing = giãn chữ theo cỡ font."""
    gap = spacing * font.size
    widths = [draw.textbbox((0, 0), ch, font=font)[2] - draw.textbbox((0, 0), ch, font=font)[0] for ch in text]
    total = sum(widths) + gap * (len(text) - 1) if spacing else draw.textbbox((0, 0), text, font=font)[2] - \
        draw.textbbox((0, 0), text, font=font)[0]
    t = draw.textbbox((0, 0), text, font=font)[1]
    x = cx - total / 2
    if not spacing:
        l = draw.textbbox((0, 0), text, font=font)[0]
        draw.text((x - l, top - t), text, font=font, fill=fill)
        return
    for ch, w in zip(text, widths):
        l = draw.textbbox((0, 0), ch, font=font)[0]
        draw.text((x - l, top - t), ch, font=font, fill=fill)
        x += w + gap


def render(size: int) -> Image.Image:
    S = size * SS
    small = size <= 32
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    pad = 0 if small else round(S * 0.03)
    box = (pad, pad, S - pad - 1, S - pad - 1)
    radius = round(S * (0.18 if small else 0.2))

    # nền gradient dọc trong ô bo góc
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    for y in range(S):
        k = y / (S - 1)
        gd.line([(0, y), (S, y)], fill=tuple(round(a + (b - a) * k) for a, b in zip(BG_TOP, BG_BOTTOM)) + (255,))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle(box, radius, fill=255)
    img.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(img)

    # dải sọc clapper ở trên (cắt theo ô bo góc)
    band_h = round(S * (0.2 if small else 0.17))
    band = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    bd.rectangle((0, 0, S, pad + band_h), fill=STRIPE + (255,))
    step = S / (4 if small else 6)
    x = -step
    while x < S + step:
        bd.polygon([(x, pad + band_h), (x + step * 0.5, pad + band_h), (x + step, 0), (x + step * 0.5, 0)],
                   fill=(26, 32, 44, 255))
        x += step
    lw = max(SS, round(S * 0.012))
    bd.rectangle((0, pad + band_h - lw // 2, S, pad + band_h + lw // 2), fill=ACCENT + (255,))
    band_mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(band_mask).rectangle((0, 0, S, pad + band_h + lw // 2), fill=255)
    band_mask = ImageChops.darker(band_mask, mask)          # chỉ phần dải nằm trong ô bo góc
    img.paste(band, (0, 0), band_mask)

    # chữ
    inner_w = S - 2 * pad
    body_top = pad + band_h
    body_h = S - pad - body_top
    if small:
        f24 = _fit(d, "24", "seguibl.ttf", inner_w * 0.86, body_h * 0.66)
        l, t, r, b = d.textbbox((0, 0), "24", font=f24)
        _text(d, S / 2, body_top + (body_h - (b - t)) / 2, "24", f24, WHITE)
    else:
        f24 = _fit(d, "24", "seguibl.ttf", inner_w * 0.66, body_h * 0.50)
        fm = _fit(d, "MEDIA", "segoeuib.ttf", inner_w * 0.68, body_h * 0.13, spacing=0.28)
        h24 = d.textbbox((0, 0), "24", font=f24)
        hm = d.textbbox((0, 0), "MEDIA", font=fm)
        g = body_h * 0.07
        block = (h24[3] - h24[1]) + g + (hm[3] - hm[1])
        top = body_top + (body_h - block) / 2
        _text(d, S / 2, top, "24", f24, WHITE)
        _text(d, S / 2, top + (h24[3] - h24[1]) + g, "MEDIA", fm, ACCENT, spacing=0.28)
    return img.resize((size, size), Image.LANCZOS)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", help="ghi ảnh xem trước các cỡ icon")
    a = ap.parse_args()
    frames = [render(s) for s in SIZES]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    frames[-1].save(OUT, format="ICO", sizes=[(s, s) for s in SIZES], append_images=frames[:-1])
    print("wrote", OUT, OUT.stat().st_size, "bytes")
    if a.preview:
        W = sum(s for s in SIZES) + 20 * len(SIZES) + 20
        sheet = Image.new("RGBA", (W, 300), (245, 245, 245, 255))
        dark = Image.new("RGBA", (W, 300), (32, 32, 32, 255))
        both = Image.new("RGBA", (W, 600))
        x = 20
        for s, f in zip(SIZES, frames):
            sheet.alpha_composite(f, (x, 150 - s // 2))
            dark.alpha_composite(f, (x, 150 - s // 2))
            x += s + 20
        both.paste(sheet, (0, 0)); both.paste(dark, (0, 300))
        both.save(a.preview)
        print("preview", a.preview)


if __name__ == "__main__":
    main()
