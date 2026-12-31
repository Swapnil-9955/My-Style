---
name: flat-cartoon-shorts-edit
description: Edit vertical 30-43 s shorts in a flat 2D cartoon explainer style. The style uses fast hard cuts placed on word onsets, a constant slow camera push-in with occasional big snap-zooms, lowercase 1-2 word white captions with a black outline at 75% of frame height, an optional 50/50 split-screen comparison layout with label chips, a looped music bed kept about 6 dB under a continuous voice-over, sparse SFX tied to on-screen actions, and a -14 LUFS master. Use it when asked to edit, cut, caption, animate, or QA a short, Reel, or TikTok "in my style" or "like the reference", or to turn illustrated scenes plus a voice-over into a finished vertical video. Covers editing only, not scripting.
---

# Flat Cartoon Shorts Edit

This skill encodes an editing style that was measured from 20 reference shorts (720x1280, 30 fps, 30.0-42.8 s).
Every number below is a measured value unless it is marked `est.`.
Evidence and method are in `references/verification-report.md`.
Scope: editing, layout, motion, captions, and sound only. Do not change script content.

**Inputs this skill expects:** a voice-over (VO) file, plus scene art for each beat. Scene art can be flattened PNGs at 1.5x the output size, or short animated clips.
For split-screen videos, it also needs one scene per panel per beat. Music and SFX are optional.
Live-action footage also works. Apply the same pacing, camera, caption, and audio rules, and skip the art-direction rules.

**Never** reuse the reference creator's footage, characters, voice, music, logos, or watermark handle.

## 1. Quick Specs

| Item | Spec |
|---|---|
| Canvas | 1080x1920 (9:16), 30 fps, SDR. The reference is 720x1280, so scale every px value by 1.5. |
| Length | 30-43 s. The VO starts at 0.00 s (20/20 videos). The video ends 0.0-1.1 s after the last word (median 0.33 s). There is no intro card and no outro. |
| Formats | **Single-scene** (9/20 references) or **split-screen 50/50 comparison** (11/20). Pick one per video. |
| Pacing, single | 28-52 cuts/min (mean 35). Shot median 1.43 s, mean 1.64 s, p10 0.80 s, p90 2.75 s. Range 0.43-4.57 s. |
| Pacing, split | 9-31 cuts/min (mean 18). Shot median 2.53 s, mean 2.97 s, p10 0.81 s, p90 5.33 s. Keep shots at or under 10.5 s. |
| First cut | Single: median 2.1 s. Split: median 3.2 s. |
| Palette (ink + fills) | Outline ink `#2E2222`. Cream `#EBE6E0`. Tan `#DBC2A3`. Mauve-grey `#998C94`. Wood `#AB7949`. Purple `#645788`. Navy `#364457`. Sky `#97B5DB`. Orange `#E3A25B`. Brown `#744B38`. Accent red `#D64C4E`. Accent blue `#3383C5`. |
| Sunset set (outdoor) | `#4F5089` `#90679F` `#D54940` `#F58E75`, with pink clouds. |
| Tone | Mean saturation 39%, mean value 67%, luma SD 48/255. Flat fills with no gradients on characters, no film grain (noise SD 0.29/255), and no consistent vignette. |
| Fonts | Captions: rounded heavy sans, all lowercase. Free stand-in: **Nunito Black** (bundled). Variant B / chips: **Archivo Black** (bundled), or Montserrat Black. |
| Safe zones | Keep faces and key props in the 25-70% height band, where the reference concentrates its detail (edge density peaks at 50-60%). The caption band is 70-80% and stays clear of key art. The bottom 18% holds flat floor or ground only (edge density 0.1-4.1%), which is also where the platform UI sits. Keep all text inside x = 6-94%. |
| Audio master | -14 LUFS integrated (20/20 measured -14.1). LRA 2 LU. Deliver at or below -1 dBTP. |
| Mix | VO is continuous. The music bed sits 6 dB under the VO (median; range 2-19 dB). Do **not** duck the bed. SFX peaks land +4 to +10 dB over the bed. |

## 2. Cut & Transition Rules

**Transition inventory (all 20 videos):**
- Hard cuts are used for 100% of scene changes.
- No cross-dissolves, wipes, or whip-pan transitions appear between scenes.
- White flash frames: 0 in single-scene videos. Split-screen videos have 0-2 per video, and only on in-world flashes (a camera flash or an explosion).
- Dip-to-black: one in-world instance ("lights off", 3tt09 @17.27 s).
- In-scene light changes are allowed, at most 1 per video, over 6-10 frames: dim to night (dfw3y @13.43, tnavk @30.57) or an iris close to black (3tt09 @22.9).

**Decision tree. Run it at every VO word onset:**
```
1. Has the current shot reached its minimum length (single 0.8 s, split 1.5 s)? If not, hold.
2. Does the VO introduce a new noun, place, or action that the current frame does not show?
     -> CUT to a new scene or a new set. 62% of single-scene cuts change palette or set.
3. Does the beat stay in the same place with a new reaction or detail?
     -> CUT to a re-framing of the same set (38% of cuts): a closer shot, another character, an insert.
4. Is the reveal a detail inside the current frame?
     -> do not cut; use a SNAP zoom or a follow-PAN instead (see section 3).
5. Has the shot reached its maximum length (single 2.75 s at p90, 4.6 s hard cap; split 5.3 s at p90)?
     -> force a cut on the next word onset.
```
**Timing rules:**
- Place the cut 0-2 frames **before** the word onset. Measured: median +20 ms, 58% of cuts lead their word, and 83% fall within 100 ms of an onset (random placement would give 59%).
- About 25% of cuts land mid-word. That is allowed, so don't wait for a word to end.
- Cuts are not synced to the music beat (phase-locking R = 0.19-0.23, which is effectively random).
- Split-screen: cut both panels on the same frame (median 97% of cuts are simultaneous). Keep the divider and chips static.
- Shot length is driven by VO rate (3.78 words/s), so a typical shot holds 4-7 words.

## 3. Motion & Camera Presets

The camera is a virtual 2D camera on a flattened scene. Animate it on every frame (30 fps).
Animate characters on 2s to 4s (est. a 4-frame cycle in g5lz8 @2.2-4.7 s and bu76l @17.2-18.7 s).
Render with `scripts/camera.py`, which does sub-pixel affine moves.

| Preset | Share of shots (single / split) | Parameters | Ease |
|---|---|---|---|
| `push` | 55% / about 50% | +5%/s (IQR 3.5-7%/s; split median 3.2%/s). About +7% per shot. Center on the subject. | linear |
| `snap` (big zoom-in) | 14% / 10% | +27 to +196% (median +49%). 10-90% of travel takes 0.27-0.53 s. Starts 0.4-2.5 s into the shot, on the word that names the detail. | ease-in-out sine, `--move 0.7` |
| `pull` (big pull-out) | 11% / 14% | -21 to -48% (median -35%), with a 0.13-1.1 s move that reveals the wider gag. | ease-in-out sine |
| `hold` | 21% / 24% | no move. Use it when the character animation carries the shot. | n/a |
| `pan` (follow) | est. 1-3 per video | Follows a moving object across the set and can chain into a tilt. Example: V6 @20.0-20.8 s, a 0.8 s pan right then tilt up, used instead of a cut. | ease-in-out sine |
| `shake` | 27 events in 20 videos | Lasts 4-8 frames (median 0.17 s). Per-frame offset 1.8% of width, alternating sign, decaying. Use only on explosions and impacts (V6 @6.27 s). | n/a |

- Combine moves when needed. Example: push + tilt down to reveal a prop (V6 @17.47-18.07 s, +70% in 0.6 s).
- Camera moves happen inside shots. A move never replaces the cut on a scene change.
- Static UI overlays stay fixed while the camera moves under them. Example: the REC viewfinder frame at V6 @23.17-23.5 s.
- Overlay objects such as UI cards, a speedometer, a news lower-third, or a phone screen arrive on a hard cut, fully formed. There are no slide-ins or fade-ins (est. from 4 instances).
- Motion blur: none observed on camera moves.

```bash
python scripts/camera.py scene.png s01.mp4 --dur 1.5 --preset push --focus 0.5,0.48
python scripts/camera.py scene.png s02.mp4 --dur 2.0 --preset snap --zoom 1.5 --focus 0.55,0.40 --move-at 0.6 --move 0.7
python scripts/camera.py scene.png s03.mp4 --dur 1.8 --preset pull --zoom 0.65 --move-at 0.3 --move 0.7
python scripts/camera.py scene.png s04.mp4 --dur 1.0 --preset hold --shake 6 --shake-at 0.1
python scripts/camera.py scene.png s05.mp4 --dur 0.9 --preset pan --start-zoom 1.3 --from 0.3,0.5 --to 0.7,0.35 --move 0.8
```

## 4. Caption & Graphics Spec

**Variant A is the default (19/20 videos). Generate it with `scripts/make_captions.py words.json caps.ass`.**
- **Text:** lowercase. Show 1-2 words per caption (V6 0-10 s: 40 words in about 28 captions). A caption holds at most 13 characters.
- **Punctuation:** remove all of it except `?`, which stays ("a funeral?").
- **Numbers and profanity:** spell numbers out ("eighty"). Censor profanity with `*` ("f*cking", "s*it").
- **Font:** rounded heavy sans (Nunito Black, size 64 at 1080 width). Letter spacing is wide (+3.5 px at 720).
- **Size:** measured ascender-to-baseline height is 2.5% of frame height ("bam" = 32 px at 1280). The word "bam" spans 13.9% of frame width.
- **Fill and outline:** pure white fill `#FFFFFF`. Black stroke 4-5 px at 720 width (0.6% W). A soft dark drop shadow sits 2-4 px down with about 4 px blur.
- **Position:** centered at x = 49.4%, y = 74.8% (range 74.0-75.1% across 19 videos). One line only.
- **Timing:** each chunk appears on its first word's onset (median +20-33 ms) and is replaced instantly by the next chunk. There is no exit animation.
- **Animation:** pop-in from 90% to 100% scale over 3 frames (100 ms) with ease-out and no overshoot.
- **Pauses:** the caption holds through pauses up to about 1 s and clears 0.5-0.9 s into pauses of 1.5 s or longer.
- **Captions are never omitted** while the VO speaks: captions are on screen in 77-100% of frames.

**Variant B (1/20, kbvbt) is optional, for a louder "story" tone.** Use `--variant B`.
- UPPERCASE, Archivo Black, 3-4 words per caption. Cap height is 2.3% of H, and a phrase is up to 78% of W wide.
- Centered at y = 73.9%.
- Cumulative karaoke: spoken words turn `#F4C925` and upcoming words stay white. Same black stroke and shadow as variant A.

**Split-screen graphics** come from `scripts/split_overlay.py`:
- **Divider:** a 4-6 px (at 720) near-black line (`#271C18`) at x = 50%, full height.
- **Label chips:** one per panel, centered at x = 25% and 75%, y = 20.3%, chip height 4.8% of H. Rounded corners (radius about 10 px at 720) with a 4 px dark outline `#2A2220` and a soft shadow.
- **Chip text:** UPPERCASE, cream `#FFF6E6`, with a dark stroke. The chips stay on screen for the whole video.
- **Chip fills:** saturated and darker than the scene, a different hue per side. Measured: `#163425`, `#295FB2`, `#213550`, `#942624`.
- Captions in split-screen use the same variant A spec and span the divider.

**Other graphics:**
- An optional creator handle sits at y ≈ 14.5%, small (about 1.6% H), white at about 35% opacity, letter-spaced. Use the user's own handle only.
- Diegetic text, such as signs, price tags, timers, and UI cards, is drawn into the art in the same outline style. It is not a motion-graphics layer.

**Layer stack (bottom to top):**
1. Flat background set
2. Props
3. Characters (white body with a 4-6 px dark outline, plus a 3-4 px white halo when over busy art)
4. FX (fire, explosions, cash)
5. Static UI overlays (REC frame, news card)
6. Split divider and chips
7. Watermark
8. Captions

There is no vignette or grain layer.

## 5. SFX & Music Sync Rules

| Trigger (visual) | Sound | Placement | Level |
|---|---|---|---|
| Explosion or fireball appears (V6 @6.34, @24.88) | Boom or blast. Short body, not a sub-drop. | Frame of the first visible blast, 0 to +1 frame. | +8 to +10 dB over the bed |
| Crash, landing, or object impact (wcmvn @27.08, V6 @31.92) | Thud or crunch | Contact frame | +6 to +9 dB |
| Character shock or scream face (kbvbt @22.36) | Cartoon sting or vocal reaction | Expression-change frame | +4 to +7 dB |
| Clock, phone, or UI tick (up9ak @10.22) | Click or tick (>3 kHz) | Each visible tick or tap | +4 dB |
| Camera flash or white-out | Shutter or flash pop | The flash frame | +4 to +6 dB |

- **Density:** about 10 SFX/min (63 events in 10 videos), and 0-18 per video.
- **SFX follow actions, not cuts.** Only 15% of cuts carry an SFX. Do not put whooshes on cuts or on snap-zooms.
- **SFX sound profile:** spectral centroid median 2.6 kHz. 60% sit in 800 Hz-3 kHz, 35% above 3 kHz, and 5% below 800 Hz. Decay median 130 ms (IQR 45-290 ms).
- **Music:** one loop runs under the whole video. Ten of the 20 videos share the same 4.94 s loop: low-end heavy (about 40% of energy below 150 Hz), with a slow pulse. The others use 110-200 BPM est. loops.
- **No drops, no intentional silences, no risers.** The bed is present in ≥92% of 50 ms windows.
- **VO edit:** trim pauses so the longest gap is about 0.7 s (median of per-video maxima). Target 3.4-4.2 words/s.
- Mix in this order, with no sidechain: VO at 0 dB → bed at -6 to -10 dB → SFX → `loudnorm=I=-14:LRA=3:TP=-1.5`. `scripts/render.py` does this.

## 6. Asset Production Matrix (cheapest first)

| Asset | Method | Notes |
|---|---|---|
| Camera moves, shake, cuts, concat | `[Code/FFmpeg]` | `camera.py`, `render.py` |
| Captions (A/B) | `[Code/FFmpeg]` | `transcribe_words.py` → `make_captions.py` → libass burn-in |
| Split divider and label chips | `[Code/FFmpeg]` | `split_overlay.py` |
| UI cards (phone screen, news lower-third, REC frame, speedometer, price tag) | `[Code/FFmpeg]` or `[Remotion]` | Flat shapes, 4 px dark outline, Archivo Black text |
| Flat background sets (rooms, streets, sunset skyline) | `[AI Image]` or `[User Upload]` | Prompt: "flat 2D vector cartoon, thick dark outlines, no gradients, muted pastel palette, empty floor in bottom 25%". Lock the palette from section 1. |
| Stick-figure characters and poses | `[User Upload]`, `[AI Image]` (consistent character sheet), or `[Code]` (SVG rigs) | Keep the character on a separate layer so the camera can move the set and the character together. |
| Character animation (blinks, mouth, limbs) | `[Code]` (cut-out or SVG puppet, on 2s-4s) or `[AI Video]` | Short loops are enough; the camera supplies most of the motion. |
| FX (fire, explosion, cash burst) | `[Code]` (flat-shape particles) or `[Stock]` (flat cartoon FX packs) | Opaque flat fills. Use them with `shake`. |
| VO | `[User Upload]` | Continuous, close-mic, compressed |
| Music bed and SFX | `[Stock]` (royalty-free libraries) | Never rip the reference tracks. |

## 7. Workflow

1. `python scripts/transcribe_words.py vo.wav words.json`, then proofread the words and keep the timestamps.
2. Plan shots on word onsets with the section 2 decision tree. Assign presets in the section 3 proportions. Write `edl.json` (example in `references/edl-example.json`).
3. Run `python scripts/make_captions.py words.json caps.ass`. For split-screen, also run `python scripts/split_overlay.py overlay.png --left "..." --right "..."`.
4. Render with `python scripts/render.py edl.json out.mp4`. Requires ffmpeg with libass, opencv-python-headless, and numpy. Set `FFMPEG=` if ffmpeg is not on PATH.
5. Run the QA in section 8.

## 8. QA Scorecard

Auto-check with `python scripts/qa_measure.py out.mp4 --format single|split --words words.json [--stems DIR]`.
`--stems` takes a folder containing `vocals.wav` and `no_vocals.wav`, for example from `demucs --two-stems=vocals`.
The thresholds were calibrated so that 19 of the 20 reference videos pass every hard check. The one exception (3tt09) holds a single 17 s shot.

1. 9:16, 30 fps, 30-43 s.
2. Cuts/min: single 27-53, split 9-31.
3. Median shot length: single 1.0-2.1 s, split 1.5-4.8 s. Longest shot: single ≤4.6 s, split ≤10.5 s.
4. Split only: ≥75% of cuts hit both panels on the same frame.
5. No crossfades between scenes. In-scene light changes get a REVIEW flag for a human look.
6. ≤3 white flash frames, and only on in-world flashes.
7. ≥40% of shots carry a camera zoom of at least 3%. The median slow push is 0.5-15%/s.
8. Caption center at y = 73-77%, and captions visible in ≥75% of sampled frames.
9. Bottom 18% edge density <4.5%: keep the floor flat.
10. Grain noise SD <1.0.
11. Loudness -15 to -13 LUFS, LRA ≤4 LU, true peak ≤-1 dBTP (REVIEW flag).
12. Cuts within 100 ms of a word onset: ≥70% for single, ≥35% for split.
13. Speech rate 3.2-4.4 words/s, speech starts at ≤0.15 s, tail after the last word ≤1.1 s.
14. With stems: VO is 2-20 dB over the bed, and the bed drops ≤3 dB under speech (no ducking).

**Manual checks (look at 6 frames plus a contact sheet of every cut, 2 frames before and 3 after):**

15. Captions are lowercase with 1-2 words, white with a black outline and shadow, and have no punctuation except `?`.
16. Outlines are thick and dark, fills are flat, and colors come from the palette with no gradients on characters.
17. Big zooms and pull-outs land on a reveal word; shakes appear only on impacts.
18. SFX sit on actions, there are no whooshes on cuts, and the bed runs unbroken.
19. Split only: chips and divider are static, and the two panels show parallel actions.

**Fix loop (at most 3 rounds):**
- Rank the FAILs by how visible they are, in this order: pacing (2-4) → captions (8, 15) → camera (7, 17) → audio (11-14, 18) → art (9, 16).
- Fix the top 3, re-render, and re-run `qa_measure.py`.
- Stop when there are 0 FAILs and the manual checks pass, or after round 3. Then report what is still off.

## 9. Avoid (this style never does these)

- Crossfades, wipes, zoom transitions, glitch, light leaks, or whoosh-on-cut.
- Beat-synced cutting or music drops and builds.
- Keyword color pops in variant A, emoji, captions above 70% height, multi-line caption blocks, or Title Case.
- Gradients, 3D renders, photographic textures, film grain, vignettes, letterboxing, or motion blur.
- Holding a single-scene shot longer than 4.6 s. Dead air longer than 1 s. An intro or outro card.
- Ducking the music bed, silence gaps, or SFX on every cut.
