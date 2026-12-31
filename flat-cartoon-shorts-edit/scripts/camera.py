#!/usr/bin/env python3
"""Render one shot with the reference camera presets (sub-pixel, no zoompan jitter).

Source: a still image (flattened scene, ideally >= 1.5x output size) or a video clip.
Presets (values measured on the 9 single-scene reference videos, 209 shots; see SKILL.md):
  push    slow linear push-in, default +5%/s (ref median 5.0%/s, IQR 3.5-7.0)   55% of shots
  pull    pull-out to a wider framing; ref median -35% over a 0.4-1.1 s move     11% of shots
  hold    no camera move (|zoom| < 3%)                                           21% of shots
  snap    big zoom to a focus point, ease-in-out-sine; ref +27..+136% (median +49%),
          10-90% of travel in 0.27-0.53 s, starting 0.4-2.5 s into the shot      14% of shots
  pan     ease-in-out move between two focus points (follow-pan / reveal)
  Any preset can add --shake N (frames) starting at --shake-at seconds.

Usage examples:
  python camera.py bg.png shot.mp4 --dur 1.6 --preset push
  python camera.py bg.png shot.mp4 --dur 2.0 --preset snap --zoom 1.5 --focus 0.5,0.62 --move-at 0.6 --move 0.7
  python camera.py bg.png shot.mp4 --dur 0.9 --preset pan --from 0.3,0.5 --to 0.7,0.3 --move 0.8
  python camera.py bg.png shot.mp4 --dur 1.0 --preset hold --shake 6 --shake-at 0.1
Options: --w 1080 --h 1920 --fps 30 --rate 0.05 (push/pull %/s as fraction) --ffmpeg path
"""
import argparse
import math
import os
import subprocess

import cv2
import numpy as np


def ease_in_out_sine(x):
    return -(math.cos(math.pi * min(max(x, 0), 1)) - 1) / 2


def parse_pt(s):
    x, y = s.split(",")
    return float(x), float(y)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("out")
    ap.add_argument("--dur", type=float, required=True)
    ap.add_argument("--preset", default="push", choices=["push", "pull", "hold", "snap", "pan"])
    ap.add_argument("--rate", type=float, default=0.05, help="push/pull speed, fraction per second")
    ap.add_argument("--start-zoom", type=float, default=1.0)
    # pull with --zoom < 1 (e.g. 0.65 = -35%) does a big eased pull-out instead of a slow drift
    ap.add_argument("--zoom", type=float, default=1.5, help="snap target zoom (ref 1.27-2.36, median 1.49)")
    ap.add_argument("--focus", default="0.5,0.5", help="normalized focus point for snap/push")
    ap.add_argument("--from", dest="pfrom", default="0.5,0.5"); ap.add_argument("--to", default="0.5,0.5")
    ap.add_argument("--move", type=float, default=0.7, help="seconds the snap/pan move takes")
    ap.add_argument("--move-at", type=float, default=0.0)
    ap.add_argument("--shake", type=int, default=0, help="shake length in frames (4-8 typical)")
    ap.add_argument("--shake-at", type=float, default=0.0)
    ap.add_argument("--shake-amp", type=float, default=0.018, help="per-frame offset, fraction of width")
    ap.add_argument("--w", type=int, default=1080); ap.add_argument("--h", type=int, default=1920)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--ffmpeg", default=os.environ.get("FFMPEG", "ffmpeg"))
    a = ap.parse_args()

    W, H, fps = a.w, a.h, a.fps
    n = max(1, round(a.dur * fps))
    is_video = not a.src.lower().endswith((".png", ".jpg", ".jpeg", ".webp"))
    cap = cv2.VideoCapture(a.src) if is_video else None
    still = None if is_video else cv2.imread(a.src, cv2.IMREAD_COLOR)

    def source(i):
        if not is_video:
            return still
        ok, f = cap.read()
        if not ok:
            cap.set(cv2.CAP_PROP_POS_FRAMES, 0); ok, f = cap.read()
        return f

    rng = np.random.default_rng(7)
    fx, fy = parse_pt(a.focus); p0 = parse_pt(a.pfrom); p1 = parse_pt(a.to)
    proc = subprocess.Popen([a.ffmpeg, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24",
                             "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                             "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "medium", a.out],
                            stdin=subprocess.PIPE)
    for i in range(n):
        t = i / fps
        img = source(i)
        sh, sw = img.shape[:2]
        base = max(W / sw, H / sh)                     # cover-fit
        z, cx, cy = a.start_zoom, 0.5, 0.5
        if a.preset == "push":
            z = a.start_zoom * (1 + a.rate * t); cx, cy = fx, fy
        elif a.preset == "pull":
            if a.zoom < 1.0:   # big pull-out: from start_zoom/zoom down to start_zoom over --move
                p = ease_in_out_sine((t - a.move_at) / a.move)
                z0 = a.start_zoom / a.zoom; z = z0 + (a.start_zoom - z0) * p
            else:              # slow drift out, ends at start_zoom
                z = a.start_zoom * (1 + a.rate * (a.dur - t))
            cx, cy = fx, fy
        elif a.preset == "snap":
            p = ease_in_out_sine((t - a.move_at) / a.move)     # 10-90% of travel = 0.59 x move
            z = a.start_zoom + (a.zoom - a.start_zoom) * p
            cx, cy = 0.5 + (fx - 0.5) * p, 0.5 + (fy - 0.5) * p
        elif a.preset == "pan":
            p = ease_in_out_sine((t - a.move_at) / a.move)
            cx, cy = p0[0] + (p1[0] - p0[0]) * p, p0[1] + (p1[1] - p0[1]) * p
            z = max(a.start_zoom, 1.0)
        s = base * z
        # keep the frame covered: clamp center so no borders show
        half_w, half_h = W / (2 * s), H / (2 * s)
        px = min(max(cx * sw, half_w), sw - half_w); py = min(max(cy * sh, half_h), sh - half_h)
        dx = dy = 0.0
        if a.shake and a.shake_at <= t < a.shake_at + a.shake / fps:
            k = i - round(a.shake_at * fps)
            decay = 1 - k / max(a.shake, 1)
            dx = (1 if k % 2 == 0 else -1) * a.shake_amp * W * decay * rng.uniform(0.6, 1.0)
            dy = rng.uniform(-1, 1) * a.shake_amp * W * decay * 0.8
        M = np.float32([[s, 0, W / 2 - s * px + dx], [0, s, H / 2 - s * py + dy]])
        frame = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    print(f"{a.out}: {n} frames, preset {a.preset}")


if __name__ == "__main__":
    main()
