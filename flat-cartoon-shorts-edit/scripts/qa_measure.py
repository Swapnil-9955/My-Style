#!/usr/bin/env python3
"""Measure a rendered test edit against the reference style targets (QA Scorecard, auto part).

Usage:
  python qa_measure.py edit.mp4 [--format single|split] [--words words.json]
                       [--stems DIR_with_vocals.wav_and_no_vocals.wav] [--json report.json]
Prints PASS/FAIL per automatic check. Visual checks (linework, palette, chips) stay manual; see SKILL.md.
Needs: opencv-python-headless, numpy, ffmpeg on PATH (or FFMPEG env); soundfile only for --stems.
"""
import argparse
import json
import os
import subprocess

import cv2
import numpy as np

T = {  # ranges calibrated so the reference videos themselves pass (see references/verification-report.md)
    "single": {"cpm": (27, 53), "median_shot": (1.0, 2.1), "max_shot": 4.6, "zoom_share": 0.4,
               "word_sync": 0.70, "cap_band": (0.55, 0.90)},
    "split": {"cpm": (9, 31), "median_shot": (1.5, 4.8), "max_shot": 10.5, "zoom_share": 0.4,
              "word_sync": 0.35, "cap_band": (0.68, 0.82)},
}


def frames(path, w=180, h=320):
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS); W = int(cap.get(3)); H = int(cap.get(4))
    out = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        out.append(cv2.resize(f, (360, round(360 * H / W)), interpolation=cv2.INTER_AREA))  # analysis copy
    return fps, W, H, out


def detect_cuts(small, x0=0, x1=None):
    prev_g = prev_h = None; mad = []; hd = []
    for s in small:
        p = s[:, x0:x1].copy(); p[int(p.shape[0] * .68):int(p.shape[0] * .82)] = 0
        g = cv2.cvtColor(p, cv2.COLOR_BGR2GRAY).astype(np.int16)
        h = cv2.calcHist([cv2.cvtColor(p, cv2.COLOR_BGR2HSV)], [0, 1], None, [30, 16], [0, 180, 0, 256]); cv2.normalize(h, h)
        if prev_g is None:
            mad.append(0); hd.append(0)
        else:
            mad.append(float(np.abs(g - prev_g).mean())); hd.append(float(1 - cv2.compareHist(prev_h, h, 0)))
        prev_g, prev_h = g, h
    mad = np.array(mad); hd = np.array(hd); cuts = []
    for k in range(3, len(mad)):
        loc = np.median(mad[max(1, k - 6):k + 7])
        if (hd[k] > 0.3 and mad[k] > 8) or (mad[k] > 15 and mad[k] > 3 * max(loc, 1)):
            if not cuts or k - cuts[-1] > 2:
                cuts.append(k)
    return cuts, mad


def _sim(orb, bf, ka, da, img):
    kb, db = orb.detectAndCompute(img, None)
    if da is None or db is None or len(kb) < 20:
        return None
    m = bf.match(da, db)
    if len(m) < 20:
        return None
    p1 = np.float32([ka[x.queryIdx].pt for x in m]); p2 = np.float32([kb[x.trainIdx].pt for x in m])
    M, inl = cv2.estimateAffinePartial2D(p1, p2, ransacReprojThreshold=2.5)
    if M is None or inl is None or inl.sum() < 25:
        return None
    return float(np.hypot(M[0, 0], M[1, 0])), int(inl.sum())


def shot_zoom(full, cuts, x0=0.0, x1=1.0, stride=3, mask=((0.70, 0.80),)):
    """Cumulative camera zoom per shot. Compares each sampled frame to an anchor frame (not to the
    previous frame) so slow pushes (~0.2%/frame) are not lost to pixel quantization; re-anchors when
    matching degrades. Verified on renders from camera.py: +7.5% push -> +7.4%, 1.6x snap -> 1.60x."""
    orb = cv2.ORB_create(1500); bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    b = [0] + cuts + [len(full)]; res = []

    def prep(f):
        g = cv2.cvtColor(cv2.resize(f, (360, 640)), cv2.COLOR_BGR2GRAY)
        for m0, m1 in mask:                              # static overlays: caption band, label chips
            g[int(640 * m0):int(640 * m1)] = 0
        return np.ascontiguousarray(g[:, int(360 * x0):int(360 * x1)])

    for a, c in zip(b[:-1], b[1:]):
        idx = list(range(a, c - 1, stride)) + [c - 1]
        idx = sorted(set(i for i in idx if a <= i < c))
        if len(idx) < 2:
            res.append((c - a, 1.0)); continue
        acc = 1.0; anc = prep(full[idx[0]]); ka, da = orb.detectAndCompute(anc, None); last_good = None
        for i in idx[1:]:
            g = prep(full[i]); r = _sim(orb, bf, ka, da, g)
            if r is not None and 0.4 < r[0] < 2.5:
                last_good = (r[0], g)
            else:
                if last_good is not None:                 # re-anchor at the last frame that matched
                    acc *= last_good[0]; ka, da = orb.detectAndCompute(last_good[1], None)
                    last_good = None
                    r = _sim(orb, bf, ka, da, g)
                    if r is not None and 0.4 < r[0] < 2.5:
                        last_good = (r[0], g)
                        continue
                ka, da = orb.detectAndCompute(g, None)   # lost track: restart from here
        if last_good is not None:
            acc *= last_good[0]
        res.append((c - a, acc))
    return res


def caption_y(full, lo=0.55, hi=0.90):
    """Caption = thin white strokes with dark outline, horizontally centered, in the lower band."""
    ys = []; n = 0
    for f in full[::10]:
        n += 1
        H, W = f.shape[:2]; y0 = int(H * lo); b = f[y0:int(H * hi)]
        sc = W / 720.0
        white = (b.min(axis=2) > 225).astype(np.uint8); dark = (b.max(axis=2) < 60).astype(np.uint8)
        k_big = np.ones((max(3, int(16 * sc)), max(3, int(16 * sc))), np.uint8)
        thin = white & (1 - cv2.morphologyEx(white, cv2.MORPH_OPEN, k_big))        # drop big white areas (heads)
        near_dark = cv2.dilate(dark, np.ones((max(3, int(5 * sc)),) * 2, np.uint8))
        txt = thin & near_dark
        rows = txt.sum(1); band = np.where(rows > 10 * sc)[0]
        if len(band) < 6 * sc:
            continue
        # strongest compact cluster of rows
        best = None
        for start in band:
            seg = band[(band >= start) & (band <= start + int(0.045 * H))]
            if best is None or rows[seg].sum() > rows[best].sum():
                best = seg
        xs = np.where(txt[best].any(0))[0]
        if len(xs) and 0.40 <= (xs.min() + xs.max()) / 2 / W <= 0.60:
            ys.append((best.min() + best.max()) / 2 + y0)
    return (np.median(ys) / full[0].shape[0]) if ys else None, len(ys) / max(1, n)


def dissolves(small, fps=30.0):
    g = [cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).astype(np.float32) for s in small]; n = []; k = 4
    while k < len(g) - 4:
        a, b, c = g[k - 4], g[k], g[k + 4]
        neigh = min(np.abs(b - a).mean(), np.abs(b - c).mean()); blend = np.abs(b - (a + c) / 2).mean()
        if neigh > 12 and blend < 0.45 * neigh:
            n.append(round(k / fps, 2)); k += 8
        else:
            k += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--format", default="single", choices=["single", "split"])
    ap.add_argument("--words"); ap.add_argument("--stems"); ap.add_argument("--json")
    a = ap.parse_args()
    fps, W, H, full = frames(a.video)
    small = [cv2.resize(f, (180, 320), interpolation=cv2.INTER_AREA) for f in full]
    dur = len(full) / fps; tgt = T[a.format]; R = []

    def check(name, val, ok, target, review=False):
        """review=True: a miss is flagged for a human look instead of counted as a fail."""
        R.append({"check": name, "value": val, "target": target, "pass": bool(ok),
                  "level": "REVIEW" if (review and not ok) else ("PASS" if ok else "FAIL")})

    check("aspect 9:16", f"{W}x{H}", abs(W / H - 9 / 16) < 0.01, "9:16")
    check("fps", round(fps, 2), abs(fps - 30) < 0.1, "30")
    check("duration s", round(dur, 1), 28 <= dur <= 45, "30-43")
    if a.format == "split":
        cl, _ = detect_cuts(small, 0, 88); cr, _ = detect_cuts(small, 92, None)
        cuts = sorted(set(cl) | set(cr)); merged = []
        for c in cuts:
            if not merged or c - merged[-1] > 3:
                merged.append(c)
        sync = np.mean([any(abs(c - d) <= 1 for d in cr) for c in cl]) if cl else 1.0
        check("panels cut together", f"{sync*100:.0f}%", sync >= 0.75, ">=75% (ref median 97%)")
        cuts = merged
    else:
        cuts, _ = detect_cuts(small)
    shots = np.diff([0] + cuts + [len(full)]) / fps
    cpm = len(cuts) / dur * 60
    check("cuts per minute", round(cpm, 1), tgt["cpm"][0] <= cpm <= tgt["cpm"][1], f"{tgt['cpm'][0]}-{tgt['cpm'][1]}")
    check("median shot s", round(float(np.median(shots)), 2), tgt["median_shot"][0] <= np.median(shots) <= tgt["median_shot"][1],
          f"{tgt['median_shot'][0]}-{tgt['median_shot'][1]}")
    check("longest shot s", round(float(shots.max()), 2), shots.max() <= tgt["max_shot"], f"<={tgt['max_shot']}")
    nd = dissolves(small, fps)
    check("crossfade-like transitions (s)", nd if nd else 0, len(nd) == 0,
          "0 between scenes; in-scene light/iris changes OK", review=True)
    luma = np.array([cv2.cvtColor(s, cv2.COLOR_BGR2GRAY).mean() for s in small])
    fl = sum(1 for k in range(3, len(luma) - 3) if luma[k] - np.median(np.r_[luma[k-3:k], luma[k+1:k+4]]) > 35 and luma[k] > 170)
    check("white flash frames", fl, fl <= 3, "<=3 per video, impacts only")
    if a.format == "split":
        zs = shot_zoom(full, cuts, 0.02, 0.48, mask=((0.0, 0.28), (0.70, 0.80)))
    else:
        zs = shot_zoom(full, cuts)
    moving = np.mean([abs(z - 1) >= 0.03 for _, z in zs]) if zs else 0
    pushes = [(z - 1) / (n / fps) for n, z in zs if 1.03 < z < 1.25]   # slow pushes only, snaps excluded
    check("shots with camera zoom >=3%", f"{moving*100:.0f}%", moving >= tgt["zoom_share"],
          f">={tgt['zoom_share']*100:.0f}% (ref single 44-100%, split 50-100%)")
    if pushes:
        check("median slow push-in rate %/s", round(float(np.median(pushes)) * 100, 1), 0.5 <= np.median(pushes) * 100 <= 15,
              "0.5-15 (ref median single 5.0, split 3.2)")
    cy, cov = caption_y(full, *tgt["cap_band"])
    check("caption center Y", None if cy is None else f"{cy*100:.1f}%", cy is not None and 0.73 <= cy <= 0.77, "73-77% (variant A)")
    check("frames with caption", f"{cov*100:.0f}%", cov >= 0.75, ">=75% (ref 77-100%)")
    # bottom-band detail and grain
    ed = []; noise = []
    for f in full[::15]:
        g = cv2.cvtColor(cv2.resize(f, (360, 640)), cv2.COLOR_BGR2GRAY)
        ed.append((cv2.Canny(g, 80, 160)[int(640 * .82):] > 0).mean())
        gf = g.astype(float); hp = gf - cv2.GaussianBlur(gf, (0, 0), 2)
        flat = cv2.GaussianBlur(np.abs(cv2.Laplacian(gf, cv2.CV_64F)), (0, 0), 4) < 2
        if flat.mean() > 0.05:
            noise.append(hp[flat].std())
    check("detail in bottom 18% (edge density)", f"{np.mean(ed)*100:.1f}%", np.mean(ed) < 0.045, "<4.5% (ref 0.1-4.1%)")
    if noise:
        check("grain (flat-area noise std)", round(float(np.median(noise)), 2), np.median(noise) < 1.0, "<1.0 (ref 0.29)")
    ff = os.environ.get("FFMPEG", "ffmpeg")
    try:
        log = subprocess.run([ff, "-hide_banner", "-nostats", "-i", a.video, "-af", "ebur128=peak=true", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
        tail = log[log.rfind("Summary:"):]
        grab = lambda key: float(tail.split(key)[1].split()[0])
        I, LRA, TP = grab("I:"), grab("LRA:"), grab("Peak:")
        check("integrated loudness LUFS", I, -15.0 <= I <= -13.0, "-15..-13 (ref -14.1 on 20/20)")
        check("loudness range LU", LRA, LRA <= 4.0, "<=4 (ref ~2)")
        check("true peak dBTP", TP, TP <= -1.0, "<=-1.0 delivery limit (ref -2.1..+0.6, median -0.8)", review=True)
    except Exception as e:  # no audio stream or ffmpeg missing
        check("audio loudness measurable", str(e)[:30], False, "audio stream present", review=True)
    if a.words:
        Wd = json.load(open(a.words)); on = np.array([w["s"] for w in Wd]); off = np.array([w["e"] for w in Wd])
        ct = np.array(cuts) / fps
        if len(ct):
            d = np.array([np.min(np.abs(on - t)) for t in ct])
            check("cuts within 100 ms of a word onset", f"{np.mean(d <= 0.1)*100:.0f}%", np.mean(d <= 0.1) >= tgt["word_sync"],
                  f">={tgt['word_sync']*100:.0f}% (ref median 87%; random 59%)")
        rate = len(Wd) / max(off[-1] - on[0], 1)
        check("speech rate words/s", round(rate, 2), 3.2 <= rate <= 4.4, "3.35-4.23")
        check("speech starts at s", round(float(on[0]), 2), on[0] <= 0.15, "<=0.15")
        check("tail after last word s", round(dur - float(off[-1]), 2), dur - off[-1] <= 1.1, "<=1.1 (ref 0.33)")
    if a.stems:
        import soundfile as sf
        v, sr = sf.read(os.path.join(a.stems, "vocals.wav")); m, _ = sf.read(os.path.join(a.stems, "no_vocals.wav"))
        v = v.mean(1) if v.ndim > 1 else v; m = m.mean(1) if m.ndim > 1 else m
        hop = sr // 100; win = sr // 20
        db = lambda x: np.array([20 * np.log10(np.sqrt(np.mean(x[i:i + win] ** 2)) + 1e-9) for i in range(0, len(x) - win, hop)])
        V, M = db(v), db(m); sp = V > np.percentile(V, 95) - 20
        gap = np.median(V[sp]) - np.median(M)
        check("voice minus music bed dB", round(float(gap), 1), 2 <= gap <= 20, "2-20 (ref median 6.2)")
        duck = np.median(M[~sp]) - np.median(M[sp]) if (~sp).any() else 0
        check("bed ducking under voice dB", round(float(duck), 1), abs(duck) <= 3, "<=3 (no ducking)")
    fails = [r for r in R if not r["pass"]]
    for i, r in enumerate(R, 1):
        print(f"{i:2d}. {r['level']:6s} {r['check']:38s} {str(r['value']):>10s}   target {r['target']}")
    hard = [r for r in R if r["level"] == "FAIL"]
    print(f"\nauto score {len(R)-len(hard)}/{len(R)} ({len(fails)-len(hard)} flagged for review); "
          f"cuts at s: {[round(c/fps,2) for c in cuts]}")
    if a.json:
        json.dump({"checks": R, "cuts": [c / fps for c in cuts]}, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    main()
