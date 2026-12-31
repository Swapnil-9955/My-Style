# Verification Report

## Inputs
The prompt's "REFERENCE INPUTS" list was empty, so the 20 MP4s in the repository `Swapnil-9955/My-Style` were used instead.
All 20 are 720x1280 H.264 at 30 fps with HE-AAC 44.1 kHz stereo audio, and run 30.0-42.8 s each.

| ID | File | Format | Length |
|---|---|---|---|
| V6 | 6.mp4 | single | 36.9 s |
| 3tt09 | snapgram.io_3tt09cdtccml.mp4 | split | 30.0 s |
| 4ualp | snapgram.io_4ualp0nfng8b.mp4 | split | 32.0 s |
| 6ne18 | snapgram.io_6ne18agj1ciz.mp4 | single | 34.7 s |
| 77qb8 | snapgram.io_77qb86814nas.mp4 | split | 33.7 s |
| bu76l | snapgram.io_bu76lzwvt0k6.mp4 | single | 35.8 s |
| dfw3y | snapgram.io_dfw3yb139zu6.mp4 | split | 34.3 s |
| g5lz8 | snapgram.io_g5lz8y3fe7yz.mp4 | single | 39.5 s |
| kbvbt | snapgram.io_kbvbt1eiocvj.mp4 | single (caption variant B) | 42.8 s |
| l46bq | snapgram.io_l46bq7zlhbhf.mp4 | split | 33.7 s |
| q4mub | snapgram.io_q4mubr8yxh04.mp4 | split | 38.4 s |
| tnavk | snapgram.io_tnavk5i25ilg.mp4 | split | 34.1 s |
| udlta | snapgram.io_udltao0rweux.mp4 | split | 31.8 s |
| up9ak | snapgram.io_up9akwj1y4r0.mp4 | single | 38.1 s |
| uy8n1 | snapgram.io_uy8n1tv523et.mp4 | split | 33.3 s |
| vua9c | snapgram.io_vua9cpy5hoii.mp4 | split | 42.2 s |
| w0zkn | snapgram.io_w0zknpwm21oo.mp4 | single | 37.0 s |
| wcmvn | snapgram.io_wcmvn2wrd7jt.mp4 | single | 37.9 s |
| wjdnl | snapgram.io_wjdnlhm65uu8.mp4 | single | 39.2 s |
| zt6w2 | snapgram.io_zt6w2vt9e2xt.mp4 | split | 33.6 s |

## Tools
- ffmpeg 9.0 (imageio-ffmpeg static build): decoding, ebur128 loudness, and contact sheets.
- OpenCV 4: per-frame analysis.
  - Cut detection used HSV-histogram distance plus mean absolute difference against a local median, with the caption band masked. Split videos were detected per panel.
  - Camera zoom used ORB features with a RANSAC similarity transform, measured anchor-to-frame (see Corrections).
  - Caption geometry used white-fill-with-dark-stroke pixel masks.
  - Palette used k-means on about 2,400 downsampled frames.
- faster-whisper `base.en`: word timestamps only, used to measure cut and caption sync. The script content was not analyzed.
- Demucs `htdemucs` with `--two-stems=vocals`: voice vs. non-voice levels, SFX isolation, and the music loop period.

## What was inspected visually
- **Overview sheets** at 1 frame every 2 s: V6, 3tt09, kbvbt.
- **Format survey:** 2 frames from each of the 20 videos. **Caption survey:** 4 caption crops from each of the 20.
- **Cut contact sheets** (2 frames before each cut, the cut frame, and 2 after; 5 frames per cut):
  - All 19 cuts in V6.
  - 10 cuts in l46bq.
  - Motion runs: V6 @17.4-18.1, 20.0-20.8, 23.3-23.6, 31.1-31.5, 6.0-6.4; 3tt09 @0.3, 7.7-8.2, 11.1-11.6, 15.3-16.3, 17.2, 20.8, 22.9, 25.1.
  - Flagged dissolve candidates: 3tt09 @22.9, 77qb8 @18.53, dfw3y @13.43, tnavk @30.57. All four were in-scene lighting changes, not cross-dissolves.
- **Caption frames:** frame-by-frame caption animation in V6 @0.87-1.10, 2.57-2.80, 6.03-6.27. Variant B karaoke in kbvbt, at 12 word onsets.
- **UI and overlay entries:** kbvbt @22.27-26.17. **SFX trigger frames:** 22 events in 6 videos.
- **Full-res crops:** captions (V6 @6.25), label chips (3tt09 @1.0, l46bq @5.0), and variant B (kbvbt @1.0).

## Corrections made during analysis
1. **Zoom measurement.** The first zoom estimate chained frame-to-frame ORB transforms, and that method under-reads slow pushes by about 3x (a +7.5% test render read +0.8%).
   - It was replaced with anchor-to-frame matching, which was validated on renders with known moves: push +7.5% → +7.3%, snap +60% → +60.6%, pull -7% → -6.9%, pan 0% → 0.0%.
   - All camera numbers in SKILL.md come from the corrected method.
2. **Split-screen camera share.** The first pass reported 82% static shots for split videos. That was an artifact: the static chips and divider dominated the feature matches.
   - With the chip band masked, split shots measure 62% push-in, 14% pull-out, and 24% hold.
3. **Music vs. SFX.** Ten videos share one music loop (period 4.94 s). Non-periodic "events" that recur at the same timestamps across those videos belong to the track, not to SFX, so they were removed.
   - The remaining 63 unique events give the SFX density of 10/min.

## Limitations and assumptions
- **Animation frame rate** (characters on 2s-4s) and **follow-pan frequency** are estimates from short windows, marked `est.`.
- **Fonts** were matched by eye. Nunito Black and Archivo Black are free stand-ins, calibrated to the measured glyph size: 0-3% width error and 0-1 px height error against reference crops.
- **SFX categories** come from looking at the frames at each event plus spectral centroid and decay measurements. No audio was listened to.
- **Overlay entry style** (UI arrives on a cut, fully formed) is based on 4 instances.
- **Beat detection:** tempo estimates for the 10 non-shared beds are unreliable (periodicity 0.08-0.45). Only "no beat-synced cutting" is a firm finding (phase-locking R = 0.19-0.23).
- **Shot lengths** come from automatic cut detection. Contact sheets confirmed every cut in V6 (19/19) and the sampled cuts in l46bq and 3tt09. Same-palette cuts between near-identical frames could still be missed.
- No reference footage, audio, art, or logo is included in this package.

## QA calibration
`scripts/qa_measure.py` was run on all 20 references.
- 19/20 have no hard FAIL. 3tt09 fails one check: its longest shot is 17.27 s, an outlier that uses camera moves instead of cuts.
- REVIEW flags: true peak above -1 dBTP on 12 videos, and the 4 in-scene light changes.
- Synthetic end-to-end renders built from original shapes (single and split) score 21/21 with 0 REVIEW flags.
