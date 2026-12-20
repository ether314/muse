# Handoff: finishing the hero render without a new Muse call

State as of Dec 20, 2026. Written so a fresh session, cloud or local, can pick up without the chat history.

## What is in this branch

- Pipeline, tests and docs: `README.md` explains every step. `python -X utf8 -W error::ResourceWarning -m unittest
  discover -s tests` runs 19 tests against mock servers (about 2.5 minutes, no network, no spend); all passed at the
  last run.
- `runs/20261220-060708-custom/`: the one full 30-second Muse render (billed $2.376). `muse_raw.mp4` (720x1280,
  24 fps, 720 frames) is the source for every fix below. Frame numbers here are 0-based indexes into it
  (frame = seconds x 24). `final_native.mp4` and `final_joe.mp4` are the current phone cuts, with the defects below.
- `runs/20261220-051403-lidar/`, `runs/20261220-055456-custom/` and `previews/`: the two 4-second probes and test
  clips.
- `inputs/`: the reference photo (`face_original.webp`, `face.png`) and `hero_plan.json`.
- `retouch-prototypes/`: scratch scripts from the tooth investigation (table below). They need numpy and
  opencv-python; the main pipeline needs only `requests` and ffmpeg.

## Rules that still apply

- **No new Muse render** (probe about $0.32, full 30 s about $2.40) without the owner's explicit yes for that
  render. About $12 of OpenRouter credit was left. OpenRouter holds a job's estimated cost against a share of the
  balance, so a render can be refused with HTTP 402 even when the balance covers it; nothing is charged when that
  happens.
- **Keys:** set `OPENROUTER_API_KEY` and `CARTESIA_API_KEY` as real environment variables (they win over `.env`).
  `.env` is git-ignored and is not in this repository. Never paste keys into chat or commit them. This repository
  is public.
- Cartesia calls (a few lines of speech, a transcription) cost cents and are fine. Muse calls are the ones that
  need approval.
- Use the owner's own face and voice only, keep the `AI-GENERATED` badge and file metadata, and switch on the
  platform's AI-content label when posting.

## Defects in the render, to fix in post

1. **"Lights out." is said twice**, at 14.36 to 14.82 s and at 17.20 to 17.70 s. The aligner matched the second, so
   in `final_joe.mp4` Muse's own voice plays un-ducked at about 14.4 s and the Joe line and its punch card only
   appear at 17.1 s.
2. **The world changes before the command words.** Day to night is a hard cut at frame 336 (about 14.0 s), 0.4 s
   before the first "Lights out."; the snow starts about 0.8 s before "Let it snow.".
3. **A magenta flare patch on the hair** when the sun flare is near the head: about 4.5 to 5.5 s, 10.8 to 13.75 s
   and 25.9 to 26.5 s. Muse also has an internal jump at frame 133 (5.54 s).
4. **The rooftop dissolves back early** (about 25.2 to 26.0 s), so the loop is soft.
5. **Teeth** (below).

## Planned edit around 0:18 (the snow cut), not done yet

Cut the source from about 13.96 s to about 16.5 s so the existing day-to-night hard cut lands straight in the later
night footage; the lighting change hides the pose change. The mouth is closed at about 16.5 s and starts to open
about 16.6 s, just before the second "Lights out." at 17.20 s. That removes the first stretch of night dead air and
the duplicate line without writing repeat-handling code, and shortens the video to about 27 s. Crossfade the audio
at the splice. Optional: a 4 to 6% punch-in to hide the splice, and a color cleanup of the hair flare.

Then build the cuts from the edited video. `media.finalize` hard-codes the run's `muse_raw.mp4`, so `finish` needs
a `--source` option (plus a test). The speech-to-text cache is keyed by the audio's hash, so an edited video is
simply transcribed again for a few cents.

## Tooth repair, not done yet

**The problem:** a small, jagged, beige tooth near one corner of the smile, right of centre in the frame, with a
notched top, a spiky bottom edge and a dark triangular shadow between it and the incisor. Visible from about 7.75
to 9.0 s (frames about 186 to 216); at frame 204 it sits at roughly x 420 to 446, y 640 to 660. Other bad teeth:
9.0 to 9.9 s (smeared, with a diagonal crack-like line while talking), the night frames 528 to 549 (about 22.0 to
22.9 s; irregular yellow teeth and a dark gap near frame 537), about 26.2 s and about 29.5 s. Also check 12 to
13.5 s, 14.4 to 14.7 s, 17 to 19 s, 26 to 26.4 s and 27 to 29.9 s.

**Numbers for this dim footage** (OpenCV float Lab): lips a* about 31 to 40; teeth a* about 9 to 15 and L* about
33 to 48; deep shadow L* under 13.

**What worked:** `headtrack.py`, a rigid head tracker (Lucas-Kanade points plus RANSAC `estimateAffinePartial2D` on
a box that excludes the mouth, chained forward and backward from a reference frame). `T[k]` maps reference-frame
coordinates to frame k. In the stabilized view the teeth hold still from frame 189 to 213 even though the head
turns a lot (about 7.6 to 8.5 s).

**What did not work:** color-based gap filling (`tooth.py`, `tooth_preview.py`: painted nothing), Lab k-means
(`kmeans_test.py`: picked pale chin skin), a mouth-point optical-flow track (`track.py`, `track.json`: drifts during
the smile) and a flat-color fill of the tooth hull (a muddy mauve patch).

**Best so far** (`toothfix.py`, `toothfix_view.py`): in the stabilized frame take a small head-locked box, mask the
tooth pixels (`a* < 22` and `L* > 22`), take their convex hull, fill only the hull pixels that are not tooth from
the nearby tooth pixels (Gaussian-weighted, sigma 3.2), blend with a soft alpha, and warp the overlay back through
`T[k]`. It keeps the tooth's shading and fills the notches, but leaves dark speckles along the bottom edge and the
tooth still looks lumpy. Next ideas: close or dilate the keep mask, add a seam and a soft shadow, or repaint only
the outline.

Before/after check, as it was run (from the repo root):

    REF=204 K0=186 K1=219 BOX=270,440,460,610 RECT=417,634,449,663 WIN=380,630,80,44 Z=7 python retouch-prototypes/toothfix_view.py runs/20261220-060708-custom/muse_raw.mp4 out.jpg 192 198 204 210

If a retouch module goes into `vlogkit/`, import numpy and cv2 lazily with a clear error message, so the main
pipeline stays `requests` plus ffmpeg.

| Script in `retouch-prototypes/` | What it does |
|---|---|
| `frame_sheet.py VIDEO OUT.jpg COLSxROWS WIDTH t1 t2 ...` | contact sheet of frames at chosen times |
| `crops.py VIDEO OUT.jpg COLSxROWS W H ZOOM t:cx:cy ...` | zoomed crops at chosen times and centers |
| `headtrack.py` | module: `head_chain(grays, ref, k0, k1, box)` |
| `stab_view.py` | head-stabilized close-ups (env `REF K0 K1 BOX WIN Z COLS`) |
| `toothfix.py`, `toothfix_view.py` | the repair and its before/after view |
| `track.py`, `survey.py`, `zoom5.py`, `zoomrel.py` | the mouth-point tracker and the close-up sheets built on it |
| `kmeans_test.py`, `tooth.py`, `tooth_preview.py` | approaches that failed, kept for reference |
| `words.py RUN` | what the render says and when, next to the voice track and how Joe's voice was fitted (put the repo root on `PYTHONPATH`; it imports `vlogkit`) |

## What to do next

Check with the owner that they want to go ahead; they paused the fixes while moving the work to the cloud. Then: the
tooth repair and the 0:18 edit on a copy of `muse_raw.mp4`, `finish --source`, check frames and the voice match on
the result, share compressed copies of both cuts (the originals are about 48 MB each), and update the README's
"Rendered once" notes.
