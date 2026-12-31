#!/usr/bin/env python3
"""Voice-over -> word timestamps JSON for captions and cut timing.
Usage: python transcribe_words.py vo.wav words.json [--model base.en]
Needs: pip install faster-whisper   (runs on CPU; base.en is enough for timing)
Always proof-read the words against the script; fix spellings in the JSON, keep the times.
"""
import argparse
import json

from faster_whisper import WhisperModel

ap = argparse.ArgumentParser()
ap.add_argument("audio"); ap.add_argument("out"); ap.add_argument("--model", default="base.en")
a = ap.parse_args()
m = WhisperModel(a.model, device="cpu", compute_type="int8")
segs, _ = m.transcribe(a.audio, word_timestamps=True)
words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
json.dump(words, open(a.out, "w"), indent=0)
print(f"{a.out}: {len(words)} words, {len(words)/max(words[-1]['e']-words[0]['s'],1):.2f} words/s")
