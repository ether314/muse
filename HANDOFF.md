# Handoff: the hero render, after the post-production pass

State as of Dec 20, 2026. Written so a fresh session, cloud or local, can pick up without the chat history.

## What is in this branch

- Pipeline, tests and docs: `README.md` explains every step. `python -X utf8 -W error::ResourceWarning -m unittest
  discover -s tests` runs 27 tests against mock servers (about 2.7 minutes, no network, no spend); all passed at the
  last run.
- `runs/20261220-060708-custom/`: the one full 30-second Muse render (billed $2.376).
  - `muse_raw.mp4` (720x1280, 24 fps, 720 frames) is the untouched source. Frame numbers in this file are 0-based
    indexes into it (frame = seconds x 24).
  - `retouch.json` and `muse_edit.mp4` (653 frames, 27.2 s): the repaired and trimmed copy (see "Done in post").
  - `final_native_edit.mp4` and `final_joe_edit.mp4`: the phone cuts built from `muse_edit.mp4`. These are the ones to
    post. `sync_report_edit.json` and `captions_*_edit.ass` belong to them.
  - `final_native.mp4` and `final_joe.mp4`: the first phone cuts, from the raw render, with the defects listed below.
- `runs/20261220-051403-lidar/`, `runs/20261220-055456-custom/` and `previews/`: the two 4-second probes and test
  clips.
- `inputs/`: the reference photo (`face_original.webp`, `face.png`) and `hero_plan.json`.
- `retouch-prototypes/`: the scratch scripts that `vlogkit/retouch.py` grew out of (table at the end). They need numpy
  and opencv-python; the main pipeline needs only `requests` and ffmpeg.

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
  platform's AI-content label when posting. The badge appears from the reveal ("It's me.", about 11.6 s); pass
  `--badge-from start` to `finish` to show it from the first frame. The snow layer is a synthetic addition.

## Done in post (no new Muse call)

Rebuild it with:

    python -X utf8 vlog.py retouch --run runs/20261220-060708-custom
    python -X utf8 vlog.py finish --run runs/20261220-060708-custom --source muse_edit.mp4

1. **The repeated "Lights out." and the dead air are cut.** Source frames 336 to 402 (14.0 to 16.79 s) are removed
   from picture and sound, with a 0.12 s audio crossfade. The day-to-night hard cut now lands on a closed-mouth night
   frame at 14.0 s, and the one remaining "Lights out." starts at 14.41 s.
2. **Teeth, two zones, second pass.** Zone A: the ragged upper tooth right of centre, now frames 185 to 217 (7.7 to
   9.0 s). Zone C: the night teeth with a black gap, now frames 486 to 562 (20.25 to 23.4 s of the source, 17.5 to
   20.6 s of the edit). Both use the head-locked repair in `vlogkit/retouch.py`. The first pass left a dark V (day)
   and slot (night) between the left tooth and the odd tooth; the second pass closes it (see the notes below). Mouth
   flicker did not increase, and the repairs survive encoding. Frames 185 and 186 (the start of zone A) show a thin
   pale edge at the odd tooth's right side for 1 to 2 frames; it is faded in over 3 frames to keep it small.
3. **Snow.** The video's own snow is faint until about 18.8 s of the source, just after "Let it snow.". A sky-only
   layer of fine flakes fades in from 18.25 s to 22.9 s so the snow arrives with the line. It never falls on the
   speaker.
4. **Voice match on the edit:** worst offset 0.25 s, on "Let it snow." (match score 0.38, the lowest). A loudness
   check of that line put the voice within 0.02 s of the video's own speech, so the flag may be the measurement. Check
   it by eye; `final_native_edit.mp4` is the safe cut.

## Still open

- **Teeth not touched:** the talking-mouth teeth at 9.0 to 9.9 s (frames 216 to 238; blurry, with a thin dark line,
  judged riskier to repair than to leave), and brief spots near 26.2 s and 29.5 s. Add a zone for each with the same
  recipe: pick a reference frame where the odd tooth is clear, sample the Lab values, set the rectangles, compare
  before and after on contact sheets, and check the mouth for flicker.
- **The night arrives 0.4 s before "Lights out."** To land it on the words, raise `cut.to` by about 10 frames and check
  that the mouth is still closed on the new join frame.
- **A magenta flare patch on the hair** when the sun flare is near the head: about 4.5 to 5.5 s, 10.8 to 13.75 s and
  25.9 to 26.5 s of the source. Muse also has an internal jump at frame 133 (5.54 s). Not started: a chroma cleanup
  on the hair region is the idea.
- **The rooftop dissolves back early** (about 25.2 to 26.0 s of the source), so the loop is soft. There is no fix
  without a new render.

## Notes on the tooth repair

**Numbers for this dim footage** (OpenCV float Lab): lips a* about 31 to 40; teeth a* about 9 to 15 and L* about
33 to 48; deep shadow L* under 13. Night footage needed `a_max 20, l_min 19, b_min 14, lip_a 22, dark_l 14` for the
bright frames and, to catch the dim odd tooth in the rest, `a_max 21, l_min 14, b_min 8, lip_a 22, dark_l 14`.

**The "notch" is the V or slot between two teeth, not a chip.** After the first pass it survived because the closing
disc (`rn`, 3.5 px) cannot span a 10 to 13 px gap; in zone C the left tooth lay outside the window, so there was
nothing to bridge to; the biggest outline was chosen rather than the odd tooth's; and the dim odd tooth failed the
tooth test in the top rows. The second pass added `gap` (row-by-row bridge inside `notch`), the outline kept being
the one that overlaps `odd`, `bridge_vote` (a bridge seen in a quarter of the nearby frames stays closed in all of
them), `shade_w` (a smooth shading ramp, so a wide bridge shows no seam) and, for frames 488 to 521 where the odd
tooth is too dim to classify at all, a `fill` rectangle painted with the left tooth's colour. Run
`retouch-prototypes/charmap.py` to see the class of every pixel of the mouth window and why a frame fails before you
change thresholds (the scripts there read the hero run's folder; edit `RUN` or the path for another take).

**What worked:** a rigid head tracker (Lucas-Kanade points plus RANSAC `estimateAffinePartial2D` on a box that
excludes the mouth, chained forward and backward from a reference frame), then the mouth read in head-locked
coordinates at 4x supersampling, a cleaned tooth outline averaged over 5 frames, and a layered overlay (smooth the
tooth surface, add the missing tooth pixels shaded darker in a bridged notch, remove stray pixels) blended back with
a 3-frame fade in and out.

**What did not work:** plain color-based gap filling (painted nothing), Lab k-means (picked pale chin skin), a
mouth-point optical-flow track (drifts during the smile), a flat-color fill of the tooth hull (a muddy mauve patch),
and a first outline smoothing that left the black V gap and thin pale slivers in place.

| Script in `retouch-prototypes/` | What it does |
|---|---|
| `frame_sheet.py VIDEO OUT.jpg COLSxROWS WIDTH t1 t2 ...` | contact sheet of frames at chosen times |
| `crops.py VIDEO OUT.jpg COLSxROWS W H ZOOM t:cx:cy ...` | zoomed crops at chosen times and centers |
| `stab_view.py` | head-stabilized close-ups (env `REF K0 K1 BOX WIN Z COLS`) |
| `words.py RUN` | what the render says and when, next to the voice track and how Joe's voice was fitted (put the repo root on `PYTHONPATH`; it imports `vlogkit`) |
| `charmap.py ZONE 'JSON' x0 y0 x1 y1 frame ..` | per-pixel classes (tooth, to-be-filled, dark, lip) and fill alpha of the mouth window, with zone overrides as JSON |
| `tooth_sheet.py ZONE 'JSON' OUT.jpg frame ..` | raw above repaired for many frames (env `RS` scale, `COLS`), in memory, no encoding |
| `change_survey.py ZONE 'JSON'` | how many pixels the repair changes in each frame of a zone (finds where it acts, and false hits) |
| `flicker.py` | frame-to-frame change inside the mouth window, raw against `muse_edit.mp4`, per zone |
| `headtrack.py`, `toothfix.py`, `toothfix_view.py` | the first tracker and repair, now in `vlogkit/retouch.py` |
| `track.py`, `survey.py`, `zoom5.py`, `zoomrel.py`, `kmeans_test.py`, `tooth.py`, `tooth_preview.py` | older experiments, kept for reference |

## What to do next

The tooth notch fix (second pass) is in the working tree and not yet committed; its compressed copies were sent to
the owner. Ask the owner what they want from the list under "Still open". Nothing there needs a Muse call except a better loop.
Compressed copies of both edited cuts (about 24 MB each; the full-quality files are about 45 MB) were shared in the
conversation and are not in this repository.
