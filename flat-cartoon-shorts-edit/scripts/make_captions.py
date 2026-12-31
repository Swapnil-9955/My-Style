#!/usr/bin/env python3
"""Word timestamps JSON -> styled .ass captions matching the reference caption spec.

Input JSON: [{"w": "word", "s": start_sec, "e": end_sec}, ...]  (scripts/transcribe_words.py makes this)

Variant A (default, 19/20 reference videos): lowercase, 1-2 word chunks, white + black stroke,
  center at 75% height, pop-in 90%->100% over 100 ms, hard replace, no exit animation.
Variant B (1/20): UPPERCASE 3-4 word phrases, cumulative karaoke (spoken words turn #F4C925,
  upcoming words white), center at 74% height, Archivo Black.

Usage:
  python make_captions.py words.json out.ass [--variant A|B] [--w 1080 --h 1920]
         [--font "Nunito Black"] [--no-censor] [--keep-numbers]
Burn in:
  ffmpeg -i edit.mp4 -vf "ass=out.ass:fontsdir=assets/fonts" -c:a copy out.mp4
"""
import argparse
import json
import re

CENSOR = {
    "fuck": "f*ck", "fucking": "f*cking", "fucked": "f*cked", "fucker": "f*cker",
    "shit": "s*it", "shitty": "s*itty", "bitch": "b*tch", "ass": "a*s", "asshole": "a*shole",
    "damn": "d*mn", "dick": "d*ck",
}
SIZE_B = 57   # calibrated: phrase width 559 px, cap height 29 px at 720x1280 (reference)
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def num_words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        rest = n % 100
        return ONES[n // 100] + " hundred" + ("" if rest == 0 else " " + num_words(rest))
    if n < 1_000_000:
        rest = n % 1000
        return num_words(n // 1000) + " thousand" + ("" if rest == 0 else " " + num_words(rest))
    return str(n)


def clean(word: str, censor: bool, spell_numbers: bool) -> str:
    w = word.strip()
    q = w.endswith("?")
    w = w.replace("\u2019", "'")
    w = re.sub(r"[^\w'$%]", "", w)          # strip punctuation except apostrophes, $ and %
    if spell_numbers and re.fullmatch(r"\d{1,6}", w):
        w = num_words(int(w))
    if censor and w.lower() in CENSOR:
        w = CENSOR[w.lower()]
    return w + ("?" if q else "")


def chunk_words(words, max_words, max_chars, gap_break=0.25):
    chunks, cur = [], []
    for i, w in enumerate(words):
        if cur:
            prev = words[i - 1]
            text_len = len(" ".join(x["t"] for x in cur + [w]))
            ends_sentence = prev["raw"].rstrip().endswith((".", "!", "?", ","))
            if (len(cur) >= max_words or text_len > max_chars
                    or w["s"] - prev["e"] > gap_break or ends_sentence):
                chunks.append(cur)
                cur = []
        cur.append(w)
    if cur:
        chunks.append(cur)
    return chunks


def ts(t: float) -> str:
    t = max(0.0, t)
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("words"); ap.add_argument("out")
    ap.add_argument("--variant", default="A", choices=["A", "B"])
    ap.add_argument("--w", type=int, default=1080); ap.add_argument("--h", type=int, default=1920)
    ap.add_argument("--font", default="Nunito Black")
    ap.add_argument("--lead", type=float, default=0.0, help="seconds to show caption before word onset")
    ap.add_argument("--no-censor", action="store_true"); ap.add_argument("--keep-numbers", action="store_true")
    a = ap.parse_args()

    raw = json.load(open(a.words))
    words = []
    for w in raw:
        t = clean(w["w"], not a.no_censor, not a.keep_numbers)
        if t:
            words.append({"t": t, "raw": w["w"], "s": float(w["s"]), "e": float(w["e"])})

    W, H = a.w, a.h
    k = W / 720.0                                   # reference measured at 720x1280
    if a.variant == "A":
        for w in words:
            w["t"] = w["t"].lower()
        chunks = chunk_words(words, max_words=2, max_chars=13)   # ref longest: "then somebody"
        y = round(H * 0.746); size = round(64 * k); spacing = round(3.5 * k)
        bord = round(4.5 * k); hard_shad = max(1, round(2 * k)); color = "&H00FFFFFF"
    else:
        for w in words:
            w["t"] = w["t"].upper()
        chunks = chunk_words(words, max_words=4, max_chars=22)
        if a.font == "Nunito Black":
            a.font = "Archivo Black"
        y = round(H * 0.739); size = round(SIZE_B * k); spacing = round(0.5 * k)
        bord = round(4 * k); hard_shad = max(1, round(2 * k)); color = "&H00FFFFFF"

    soft_bord = bord + round(3 * k)
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{a.font},{size},{color},&H000000FF,&H00000000,&H00000000,0,0,0,0,100,100,{spacing},0,1,{bord},{hard_shad},5,40,40,0,1
Style: CapShadow,{a.font},{size},&HFF000000,&H000000FF,&H99000000,&H00000000,0,0,0,0,100,100,{spacing},0,1,{soft_bord},0,5,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    pop = r"\fscx90\fscy90\t(0,100,\fscx100\fscy100)"
    lines = []
    for i, c in enumerate(chunks):
        start = c[0]["s"] - a.lead
        last_end = c[-1]["e"]
        if i + 1 < len(chunks):
            nxt = chunks[i + 1][0]["s"] - a.lead
            # hold through short pauses; clear 0.6 s into pauses longer than 1.2 s
            end = nxt if nxt - last_end <= 1.2 else last_end + 0.6
        else:
            end = last_end + 0.6
        sx, sy = W // 2, y
        shadow = rf"{{\pos({sx + round(2*k)},{sy + round(4*k)})\blur{round(4*k)}{pop}}}"
        if a.variant == "A":
            text = " ".join(x["t"] for x in c)
            lines.append(f"Dialogue: 0,{ts(start)},{ts(end)},CapShadow,,0,0,0,,{shadow}{text}")
            lines.append(f"Dialogue: 1,{ts(start)},{ts(end)},Cap,,0,0,0,,{{\\pos({sx},{sy}){pop}}}{text}")
        else:
            # one event per active word; the first event of the chunk carries the pop-in
            for j, w in enumerate(c):
                ws = w["s"] - a.lead if j else start
                we = (c[j + 1]["s"] - a.lead) if j + 1 < len(c) else end
                parts = [(r"{\c&H25C9F4&}" + x["t"] + r"{\c&HFFFFFF&}") if n <= j else x["t"] for n, x in enumerate(c)]
                text = " ".join(parts)
                p = pop if j == 0 else ""
                lines.append(f"Dialogue: 0,{ts(ws)},{ts(we)},CapShadow,,0,0,0,,{{\\pos({sx + round(2*k)},{sy + round(4*k)})\\blur{round(4*k)}{p}}}{' '.join(x['t'] for x in c)}")
                lines.append(f"Dialogue: 1,{ts(ws)},{ts(we)},Cap,,0,0,0,,{{\\pos({sx},{sy}){p}}}{text}")
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(lines) + "\n")
    print(f"{a.out}: {len(chunks)} captions, {len(words)} words, "
          f"{len(words)/max(len(chunks),1):.2f} words/caption")


if __name__ == "__main__":
    main()
