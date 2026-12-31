#!/usr/bin/env python3
"""Transparent PNG overlay for the split-screen comparison format:
center divider + one label chip per panel (persistent for the whole video).

Measured on 720x1280 reference, scaled to output: divider 4-5 px near-black at x=50%;
chip center y=20.3%, chip height 4.7% of H, corner radius ~10 px@720, 4 px dark outline,
saturated fill per panel, cream uppercase text with dark stroke, soft drop shadow.

Usage:
  python split_overlay.py overlay.png --left "OPTION A" --right "OPTION B" \
      [--left-fill "#163425" --right-fill "#295FB2"] [--w 1080 --h 1920] [--font assets/fonts/ArchivoBlack-Regular.ttf]
Compose (two 540x1920 panels):
  ffmpeg -i left.mp4 -i right.mp4 -i overlay.png -filter_complex \
   "[0:v]crop=540:1920[l];[1:v]crop=540:1920[r];[l][r]hstack[s];[s][2:v]overlay=0:0" out.mp4
"""
import argparse
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))


def hex_rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--left", required=True); ap.add_argument("--right", required=True)
    ap.add_argument("--left-fill", default="#163425"); ap.add_argument("--right-fill", default="#295FB2")
    ap.add_argument("--w", type=int, default=1080); ap.add_argument("--h", type=int, default=1920)
    ap.add_argument("--font", default=os.path.join(HERE, "..", "assets", "fonts", "ArchivoBlack-Regular.ttf"))
    ap.add_argument("--no-divider", action="store_true")
    a = ap.parse_args()
    W, H = a.w, a.h; k = W / 720.0
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ink = (42, 34, 32, 255); cream = (255, 246, 230, 255)

    if not a.no_divider:
        d = ImageDraw.Draw(img)
        dw = max(3, round(4.5 * k))
        d.rectangle([W // 2 - dw // 2, 0, W // 2 - dw // 2 + dw - 1, H], fill=(39, 28, 24, 255))

    chip_h = round(H * 0.047); cy = round(H * 0.203)
    font = ImageFont.truetype(a.font, round(chip_h * 0.50))
    for text, fill, cx in [(a.left.upper(), a.left_fill, W // 4), (a.right.upper(), a.right_fill, 3 * W // 4)]:
        tw = font.getlength(text)
        pad = round(18 * k)
        cw = min(round(tw + 2 * pad), W // 2 - round(24 * k))
        x0, y0 = cx - cw // 2, cy - chip_h // 2
        r = round(10 * k); ol = max(2, round(4 * k))
        # soft shadow
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([x0, y0 + round(4 * k), x0 + cw, y0 + chip_h + round(4 * k)], r, fill=(0, 0, 0, 90))
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(round(4 * k))))
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([x0, y0, x0 + cw, y0 + chip_h], r, fill=hex_rgb(fill) + (255,), outline=ink, width=ol)
        d.text((cx, cy), text, font=font, fill=cream, anchor="mm",
               stroke_width=max(1, round(1.5 * k)), stroke_fill=ink)
    img.save(a.out)
    print(f"{a.out}: {W}x{H} chips '{a.left}' / '{a.right}'")


if __name__ == "__main__":
    main()
