#!/usr/bin/env python3
"""
Generate the branded social/OpenGraph image for citizix.com.

Output: static/og-default.png (1200x630) — the default og:image / twitter:image.

Design echoes the site favicon: a neon-green terminal aesthetic on a dark
background, the "Citizix" wordmark, and the slogan "Automate. Innovate. Optimize."

Requires Pillow, which the uv project provides — no manual venv needed:

    uv run --project scripts scripts/generate_og_image.py
    # or: make og-image
"""
from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ---- Canvas & palette ------------------------------------------------------
W, H = 1200, 630
OUT = os.path.join(os.path.dirname(__file__), "..", "static", "og-default.png")

BG_TOP = (11, 17, 14)
BG_BOTTOM = (6, 10, 9)
NEON = (146, 232, 74)        # terminal green (matches favicon)
NEON_BRIGHT = (182, 255, 112)
WHITE = (238, 244, 238)
MUTED = (151, 167, 156)

# ---- Fonts (macOS system fonts) -------------------------------------------
ARIAL_BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
ARIAL = "/System/Library/Fonts/Supplemental/Arial.ttf"
MONO = "/System/Library/Fonts/Menlo.ttc"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def draw_tracked(d: ImageDraw.ImageDraw, pos, text, fnt, fill, tracking) -> float:
    """Draw text with manual letter-spacing; return the ending x coordinate."""
    x, y = pos
    for ch in text:
        d.text((x, y), ch, font=fnt, fill=fill)
        x += d.textlength(ch, font=fnt) + tracking
    return x


def glow(base: Image.Image, draw_fn, blur: int) -> None:
    """Render draw_fn onto a transparent layer, blur it, composite for a neon glow."""
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer))
    base.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)))


def main() -> None:
    img = Image.new("RGBA", (W, H), BG_TOP + (255,))
    draw = ImageDraw.Draw(img)

    # Vertical background gradient
    for y in range(H):
        t = y / H
        c = tuple(int(BG_TOP[i] + (BG_BOTTOM[i] - BG_TOP[i]) * t) for i in range(3))
        draw.line([(0, y), (W, y)], fill=c + (255,))

    # Soft green radial glow in the top-right
    glowl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(glowl).ellipse([760, -260, 1360, 320], fill=(120, 220, 70, 70))
    img.alpha_composite(glowl.filter(ImageFilter.GaussianBlur(170)))

    # Faint dot grid texture
    dots = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(dots)
    for gx in range(60, W, 46):
        for gy in range(60, H, 46):
            dd.ellipse([gx - 1, gy - 1, gx + 1, gy + 1], fill=(150, 200, 120, 16))
    img.alpha_composite(dots)

    # Large faded terminal glyph as a right-side watermark
    wm = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    wmd = ImageDraw.Draw(wm)
    wmd.rounded_rectangle([835, 150, 1130, 445], radius=34, outline=(146, 232, 74, 60), width=8)
    wmd.text((905, 215), ">_", font=font(MONO, 150), fill=(146, 232, 74, 55))
    img.alpha_composite(wm)

    # Inset border frame
    frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(frame).rounded_rectangle(
        [22, 22, W - 22, H - 22], radius=30, outline=(130, 205, 110, 70), width=2)
    img.alpha_composite(frame)

    x0 = 80

    # ---- Brand row (terminal glyph + citizix.com) --------------------------
    by = 64
    draw.rounded_rectangle([x0, by, x0 + 60, by + 60], radius=12, outline=NEON, width=4)
    draw.text((x0 + 13, by + 8), ">_", font=font(MONO, 30), fill=NEON_BRIGHT)
    brand_f = font(ARIAL_BOLD, 32)
    bx = x0 + 80
    draw.text((bx, by + 12), "citizix", font=brand_f, fill=WHITE)
    draw.text((bx + draw.textlength("citizix", font=brand_f), by + 12),
              ".com", font=brand_f, fill=NEON)

    # ---- Eyeline -----------------------------------------------------------
    draw_tracked(draw, (x0 + 2, 196), "DEVOPS  ·  LINUX  ·  CLOUD  ·  INFRASTRUCTURE",
                 font(ARIAL_BOLD, 23), NEON, 2)

    # ---- Wordmark ----------------------------------------------------------
    word_f = font(ARIAL_BOLD, 150)
    glow(img, lambda d: d.text((x0, 232), "Citizix", font=word_f, fill=(146, 232, 74, 120)), 22)
    draw.text((x0, 232), "Citizix", font=word_f, fill=WHITE)

    # ---- Slogan ------------------------------------------------------------
    slogan_f = font(ARIAL_BOLD, 50)
    draw.text((x0 + 4, 410), "Automate. Innovate. Optimize.", font=slogan_f, fill=NEON_BRIGHT)

    # ---- Subtitle ----------------------------------------------------------
    draw.text((x0 + 4, 478),
              "Practical DevOps, Linux, Kubernetes & Cloud tutorials",
              font=font(ARIAL, 30), fill=MUTED)

    # ---- Terminal prompt line ---------------------------------------------
    mono = font(MONO, 26)
    px = x0 + 4
    py = 548
    draw.text((px, py), "~/citizix", font=mono, fill=MUTED)
    px += draw.textlength("~/citizix", font=mono) + 12
    draw.text((px, py), "❯", font=mono, fill=NEON)
    px += draw.textlength("❯", font=mono) + 14
    draw.text((px, py), "./deploy --automate --innovate --optimize", font=mono, fill=(190, 205, 195))

    img.convert("RGB").save(os.path.abspath(OUT), "PNG", optimize=True)
    print(f"wrote {os.path.abspath(OUT)} ({W}x{H})")


if __name__ == "__main__":
    main()
