#!/usr/bin/env python3
"""Edit decision list (JSON) -> finished 1080x1920 short in the reference style.

Steps: render every shot with camera.py -> hard-cut concat -> optional split-screen overlay ->
burn captions (.ass) -> mix VO + music bed + SFX (no ducking) -> loudnorm to -14 LUFS / -1 dBTP.

EDL format (all times in seconds; see references/edl-example.json):
{
  "format": "single" | "split",
  "vo": "vo.wav",                     # voice-over, starts at 0.0
  "music": "bed.mp3",                 # optional, looped; level relative to VO set by music_db
  "music_db": -8,                     # bed gain vs. VO (ref: voice sits 2-19 dB above bed, median 6)
  "captions": "caps.ass",             # from make_captions.py
  "overlay": "overlay.png",           # optional (split_overlay.py)
  "shots": [ {"src": "scene.png", "dur": 1.4, "preset": "push", "args": ["--rate", "0.05"]},
             {"left": "a.png", "right": "b.png", "dur": 2.5, "preset": "hold"} ],   # split shots
  "sfx": [ {"file": "boom.wav", "at": 6.17, "db": 0} ]
}
Usage: python render.py edl.json out.mp4 [--workdir build] [--w 1080 --h 1920]
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FF = os.environ.get("FFMPEG", "ffmpeg")


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"command failed: {' '.join(cmd)}\n{r.stderr[-2000:]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("edl"); ap.add_argument("out")
    ap.add_argument("--workdir", default="build"); ap.add_argument("--w", type=int, default=1080); ap.add_argument("--h", type=int, default=1920)
    a = ap.parse_args()
    E = json.load(open(a.edl)); base = os.path.dirname(os.path.abspath(a.edl))
    P = lambda p: p if os.path.isabs(p) else os.path.join(base, p)
    os.makedirs(a.workdir, exist_ok=True)
    W, H = a.w, a.h; parts = []; t = 0.0; py = sys.executable
    for i, s in enumerate(E["shots"]):
        out = os.path.join(a.workdir, f"shot{i:03d}.mp4")
        common = ["--dur", str(s["dur"]), "--preset", s.get("preset", "push"), *s.get("args", [])]
        if "src" in s:
            run([py, os.path.join(HERE, "camera.py"), P(s["src"]), out, "--w", str(W), "--h", str(H), *common])
        else:  # split shot: render each panel at half width, then hstack (panels always cut together)
            lo, ro = out.replace(".mp4", "_L.mp4"), out.replace(".mp4", "_R.mp4")
            run([py, os.path.join(HERE, "camera.py"), P(s["left"]), lo, "--w", str(W // 2), "--h", str(H), *common])
            run([py, os.path.join(HERE, "camera.py"), P(s["right"]), ro, "--w", str(W - W // 2), "--h", str(H), *common])
            run([FF, "-v", "error", "-y", "-i", lo, "-i", ro, "-filter_complex", "[0:v][1:v]hstack", "-c:v", "libx264",
                 "-pix_fmt", "yuv420p", "-crf", "16", out])
        parts.append(out); t += s["dur"]
    lst = os.path.join(a.workdir, "list.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{os.path.abspath(p)}'\n" for p in parts)
    body = os.path.join(a.workdir, "body.mp4")
    run([FF, "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", body])

    # video filters: overlay (split) then captions
    vf_in = [body]; chain = "[0:v]"; fc = []
    if E.get("overlay"):
        vf_in.append(P(E["overlay"])); fc.append(f"{chain}[1:v]overlay=0:0[v1]"); chain = "[v1]"
    if E.get("captions"):
        fonts = os.path.join(HERE, "..", "assets", "fonts").replace(":", r"\:")
        cap = P(E["captions"]).replace(":", r"\:").replace("'", r"\'")
        fc.append(f"{chain}ass='{cap}':fontsdir='{fonts}'[vout]"); chain = "[vout]"
    # audio: VO at 0 dB, music bed looped at music_db, SFX placed with adelay
    ins = []; afc = []; amix = []
    n_v = len(vf_in)
    ins += ["-i", P(E["vo"])]; afc.append(f"[{n_v}:a]aresample=48000,aformat=channel_layouts=stereo[vo]"); amix.append("[vo]")
    k = n_v + 1
    if E.get("music"):
        ins += ["-stream_loop", "-1", "-i", P(E["music"])]
        afc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={E.get('music_db', -8)}dB,atrim=0:{t:.3f}[mu]")
        amix.append("[mu]"); k += 1
    for j, s in enumerate(E.get("sfx", [])):
        ins += ["-i", P(s["file"])]
        ms = int(round(s["at"] * 1000))
        afc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,volume={s.get('db', 0)}dB,adelay={ms}|{ms}[s{j}]")
        amix.append(f"[s{j}]"); k += 1
    afc.append(f"{''.join(amix)}amix=inputs={len(amix)}:normalize=0:duration=first,atrim=0:{t:.3f},"
               "loudnorm=I=-14:LRA=3:TP=-1.5[aout]")
    cmd = [FF, "-v", "error", "-y"]
    for p in vf_in:
        cmd += ["-i", p]
    cmd += ins + ["-filter_complex", ";".join(fc + afc), "-map", chain if fc else "0:v", "-map", "[aout]",
                  "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-r", "30", "-c:a", "aac", "-b:a", "192k",
                  "-ar", "48000", "-t", f"{t:.3f}", "-movflags", "+faststart", a.out]
    run(cmd)
    print(f"{a.out}: {len(parts)} shots, {t:.2f}s")


if __name__ == "__main__":
    main()
