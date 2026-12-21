# Reality-Check Vlog

One photo of a face in, a 30-second phone selfie video out. It opens with a dare ("one thing in this video is
fake, spot it"), looks like raw phone footage for about twelve seconds, then admits the fake thing is the speaker,
who proves it by giving the world three commands it obeys on the spot. The last word snaps everything back to the
first frame, so the video loops.

**Claude** writes and directs. **Cartesia** speaks as Joe. **Meta Muse Video 2** (via OpenRouter) films it.
The finished cuts are built for phones: 1080x1920, captions inside the app-safe area, loudness set for mobile.

## The idea: "Spot the Fake"

The proof happens in the world, never in the speaker's hands. Muse Video 2 is strongest at acting, dialogue,
relighting and weather, and weakest at object handling, so the speaker never touches anything. The impossible
states are photoreal on purpose (instant night, summer snow): the proof is that it all happens in one take.

Times are measured from the rendered Joe track. Sounds in parentheses are nonverbal cues.

| Time | Beat | Joe says | The camera sees |
|---|---|---|---|
| 0.0-3.9s | hook | (breath in) "Okay, one thing in this video is fake. Spot it." | Phone still settling at arm's length; eyes lift from the screen to the lens |
| 3.9-6.1s | realism | "The sunset? The laundry?" | Head tips toward the low sun, lens flare, a gust fills the bedsheet |
| 6.1-9.2s | realism | "That pigeon? (laugh) He's a little suspicious." | The pigeon stares into the camera; one real laugh |
| 9.2-9.8s | turn | "Give up?" | Patient half-smile |
| 9.8-11.8s | turn | (breath out) "It's me." | Deadpan; the breeze dies and the street goes quiet |
| 11.8-13.0s | command | "Watch this." | A small lean in. Still completely normal |
| 13.0-15.4s | command | "Lights out." | The sun **switches off**. Full night, string bulbs on, phone-at-night grain |
| 15.4-18.3s | command | "Let it snow." (brr) | Thick summer snow, flakes in the hair, visible breath |
| 18.3-21.1s | command | "And... cut." | The whole set is **deleted** to an empty pale-gray void. Dead silence |
| 21.1-25.8s | origin | "No roof, no camera. Just one photo and an AI voice." | The void; then a split screen with the real input photo |
| 25.8-30.0s | punch | (hmm) "Looks real? Look again." | The rooftop **snaps back** to the first frame. Loop |

Other reveals: `--reveal lidar` (the world is scanned away to wireframe), `--reveal selfception` (the vlogger is a
video on a phone held by an identical vlogger, forever) and `--reveal peel` (peel reality off like a sticker; needs
hands, so expect several takes).

## Made for phones

`finish` turns Muse's 720x1280 render into two phone-ready masters:

- **Format:** 1080x1920, H.264 High, yuv420p, Muse's native 24 fps, AAC 48 kHz stereo, loudness at -14 LUFS, fast
  start. That uploads cleanly to TikTok, Reels and Shorts.
- **Captions for sound-off viewing:** every spoken phrase, in two-to-four-word groups that break where a person
  would pause. Five emphasis cards (`IT'S ME.`, `LIGHTS OUT`, `LET IT SNOW`, `CUT.`, `LOOKS REAL? LOOK AGAIN.`) pop
  on their own word.
- **Timed to what was actually said:** Muse performs the lines with its own timing, so `finish` transcribes the
  render (Cartesia `ink-whisper`, word timestamps) and then pulls each word's time onto the sound itself, because
  transcribers stamp a word that follows a pause up to a second early. Against the Joe track, where the true
  timing is known, line starts land within 0.02s.
- **Safe area:** captions sit in the lower middle, above the app's own caption and clear of the right-hand
  buttons. The AI badge sits at top-left, below the app's header.
- **Input-photo split screen:** when the speaker says "one photo", the picture cuts to the real input photo above
  the live video (`INPUT: 1 PHOTO` / `OUTPUT: AI VIDEO`) until the next line starts. `--no-receipt` turns it off.
- **AI badge:** appears on the admission ("It's me.") and stays. `--badge-from start` shows it from frame one.

Options: `--captions full|punch|none`, `--badge-from reveal|start`, `--no-receipt`, `--no-stt` (use the planned
timeline instead of listening), `--no-upscale` (keep 720p), and the voice options in "Matching the voice to the
video" below.

## The voice, and its human sounds

Scripts carry nonverbal cues in square brackets, exactly where they happen. Each machine gets what it can perform:

| Cue in the script | Cartesia (Joe's voice) | Muse (on camera) | Captions |
|---|---|---|---|
| `[laughter]`, `[chuckle]` | `[laughter]`, the one nonverbal tag Cartesia documents | "(a short, breathy laugh)" | not shown |
| `[hm]` | "Hmm." (voiced as a hum) | "(a low, amused "hmm")" | not shown |
| `[shiver]` | "Brr." | "(a shivery "brr")" | not shown |
| `[inhale]`, `[exhale]`, `[sigh]`, `[sniff]`, `[click]`, `[swallow]`, `[scoff]` | left out | performed as a stage direction | not shown |

Each Joe line is rendered on its own and trimmed of padding, so every scripted pause is its true length.

## Matching the voice to the video

Muse does not play your voice track. It speaks the lines itself, in a voice close to the reference, at its own
pace. In the two real probes it said a 4.1-second line in 3.5 to 3.7 seconds and started it 0.17 to 0.27 seconds
early, and its voice sat lower than Joe's (about 103 to 110 Hz against about 125 Hz). So `finish` makes two cuts:
`final_native.mp4` keeps Muse's voice, and `final_joe.mp4` rebuilds the real Cartesia track on the video's timing:

1. **Listens to both.** Cartesia transcribes the voice track and the video's audio with word times, and each
   word is snapped to the sound that is really there. Three traps are handled: a word the video swallowed is
   left alone instead of being pinned to the next word, a word held before a pause ("And... cut.") gets its
   pause back, and a word that follows a laugh starts where the word starts, not where the laugh does.
2. **Cuts the track into phrases** at its own pauses.
3. **Puts each phrase on the lips.** A phrase starts where the video says its first word and is sped up or
   slowed down (75% to 140%, and only when the difference is 0.08s or more) so it ends where the video's phrase
   ends. Both are measured at the same level above the video's background noise, so "start" and "end" mean the
   same thing in each.
4. **Fine-tunes by ear.** The start of each phrase is slid by up to 0.12s to where its loudness best fits the
   video's own sound.
5. **Keeps the human sounds.** A laugh or a "hmm" travels with its phrase and fades out early if the video left
   no room for it. A sound that follows a line after a pause (the "brr") is a piece of its own at natural speed.
6. **Mixes it over the video's own sound.** While a line is spoken the video's audio steps back by 20 dB, so
   Muse's voice is not heard twice, and its steady background (wind, traffic, room tone, without the voice) is
   kept under yours, so the room does not go dead. Between lines the video's sound is untouched. Your voice is
   set to the loudness Muse's voice had.
7. **Measures the result.** The finished audio is compared with the video's own speech, line by line and phrase
   by phrase, and printed; `sync_report.json` has every phrase's move, speed and offset. Above about 0.12s a
   mismatch is visible, and `finish` names those lines.

Options: `--no-fit` (lay the track over as it is), `--dry-voice` (your voice alone, without the video's sound
under it), `--revoice` (first record again the lines the video speaks at a clearly different pace, and keep the
new takes only if they need less stretching). `--revoice` is off by default: Cartesia treats speed as guidance,
and in the rehearsal a line asked for at 119% to 150% speed came back within a few percent of its first length.

## Setup

```powershell
cd muse
pip install -r requirements.txt     # just `requests`; ffmpeg must be on PATH
pip install numpy opencv-python     # optional: only for the `retouch` step (repairing a render in post)
copy .env.example .env              # then fill in the two keys (or set them as real environment variables)
python vlog.py voices               # prints Joe's voice id -> put it in .env as CARTESIA_VOICE_ID
```

## Run it

Your starting photo is staged in `inputs/` (`workspace` branch only): `face_original.webp`, `face.png` (a 4:5 face-centered
crop that gives Muse a bigger, cleaner identity reference) and `hero_plan.json` (the house script with the cast
description written for that photo).

Cheapest first; each step can be re-run on its own, and everything lives in `runs/<timestamp>/`:

```powershell
python vlog.py plan --face inputs/face.png --plan-file inputs/hero_plan.json   # or drop --plan-file and let Claude write one
python vlog.py voice                   # Joe reads each line; real timings are measured; script auto-trimmed if long
python vlog.py direct --no-claude      # the timecoded Muse prompt, built from the MEASURED timings
python vlog.py probe                   # optional 4s test, about $0.32
python vlog.py video                   # full 30s, about $2.40 (asks first)
python vlog.py finish                  # the two phone-ready cuts
python vlog.py retouch                 # optional: repair teeth, cut a stretch, add snow in post (no new Muse call)
python vlog.py finish --source muse_edit.mp4   # the phone cuts again, from the edited video
python vlog.py critique                # Claude grades keyframes and drafts a revised prompt
```

Or all at once: `python vlog.py run --face inputs/face.png --probe --critique`.
Without Claude: `python vlog.py run --face inputs/face.png --sample --no-claude` uses the house script.

| Step | Cost |
|---|---|
| Muse Video 2 | $0.08 per generated second (30s = $2.40, probe = $0.32) |
| Claude (up to 4 small calls), Cartesia (11 short lines, 2 or 3 transcriptions, a few re-recorded lines) | pennies |

Paid video calls always ask first (or need `--yes`) and refuse to run non-interactively without it.

## Repairing a render (no new Muse call)

A take can have a tooth drawn wrong or a stretch you would rather cut. `retouch` fixes those from the render you
already paid for. It writes `muse_edit.mp4` next to `muse_raw.mp4` and never changes the original. It needs two extra
packages (`pip install numpy opencv-python`); the rest of the pipeline still needs only `requests` and ffmpeg.

```powershell
python vlog.py retouch --run runs/<id>                         # reads runs/<id>/retouch.json, writes muse_edit.mp4
python vlog.py finish --run runs/<id> --source muse_edit.mp4   # final_native_edit.mp4 and final_joe_edit.mp4
```

`finish --source` listens to the edited video again (a few cents of transcription) and rebuilds the captions, the
voice match and both cuts from it. Its outputs carry a tag taken from the file name (`_edit`; change it with
`--tag`), so the first cuts are never overwritten.

`retouch.json` has three optional parts. Frame numbers are 0-based indexes into the source (frame = seconds x 24).

- `zones`: tooth repair. Each zone gives a frame range (`k0` to `k1`), a reference frame (`ref`), a tracking `box`
  over the nose and cheeks (not the mouth), the mouth window `win`, and the rectangles `wide`, `notch`, `odd` and
  `smooth` around the bad tooth. The head is tracked rigidly and the mouth is read in head-locked coordinates. The
  odd tooth's outline is cleaned up (gaps closed, spikes and stray specks removed, a dark notch bridged and
  shaded) and blended back with a short fade in and out. The Lab limits that tell a tooth from a lip or the dark of
  the mouth can be set per zone (`a_max`, `l_min`, ...); night footage needs different ones than daylight.
  Optional keys for a dark V or slot between two teeth: `gap` (the widest gap in px that is bridged row by row inside
  `notch`; the closing disc `rn` alone cannot span a gap over about 7 px), `bridge_vote` (inside `notch`, the share
  of the +-`temporal` frames that keeps a bridged pixel, so a bridge stays closed in the frames where a dim tooth drops
  out of the classification; 0 = plain majority), `shade_w` (a smooth shading ramp instead of a step at `shade_x`),
  and `fill` with `fill_frames` (a rectangle in reference coordinates, painted with tooth colour wherever it is
  neither tooth nor lip, in those frames only; for a slot with no classifiable tooth on its far side). The outline
  that is kept is the part that overlaps the `odd` rectangle most, not the biggest one.
- `cut`: `{"from": 336, "to": 403, "fade": 0.12}` removes frames 336 to 402 from the picture and the same stretch
  from the sound, with a short crossfade.
- `snow`: a deterministic layer of fine falling flakes (`start`, `end`, `fade_in`, `fade_out`, `count`), shown only
  over the blue sky and buildings and never on the speaker. It is added on top of whatever snow the video already
  has. It is a synthetic addition, so say so if you describe the video.

To choose frames, make contact sheets and close-ups with `frame_sheet.py` and `crops.py` in `retouch-prototypes/`
(workspace branch). The repair cleans up a shape; it does not draw a new tooth, so judge it at the size people will
watch, on a phone, not at 8x zoom.

How the first use was checked: frame-to-frame change inside the mouth did not go up (4.31 to 4.21 and 3.34 to 3.28
mean absolute change in the two zones), untouched frames matched the source at 45 dB PSNR, the audio splice has no
click, and the close-ups were compared before and after, both from the raw frames and from the encoded file.

The second pass removed the dark V or slot that was still left between the left tooth and the odd tooth (zone A,
7.7 to 9.0 s of the source; zone C, 20.25 to 23.4 s, which is 17.5 to 20.6 s of the edit). It was checked the same way:
mouth-window flicker did not rise (4.49 to 4.41 and 3.26 to 3.26 in the two windows, and inside the repaired rectangle
5.37 to 5.04 and 3.49 to 3.28), every frame of the new cut stays within compression noise of the previous one (at
least 41.8 dB PSNR, median 45.9 dB), and head-locked close-ups of the old and new cuts were compared at 1080x1920.

## How Claude is used (the middleware)

1. **Writer:** sees the photo, describes only what is visible (hair, clothing, light) to lock the cast, and writes
   the lines with beat, emotion, speed, pause, nonverbal cues and a per-line visual.
2. **Script doctor:** Joe's lines are rendered *first* and measured. If speech overruns the clip, Claude cuts it
   and only the changed lines are re-synthesized.
3. **Director:** rewrites the Muse prompt around the **measured** timecodes. `--no-claude` uses the house prompt
   as written.
4. **QA:** after the render, grades keyframes (taken just before each next line, when a change has landed) and
   proposes a revised prompt.

## What is verified and what is not

**Tested:** `python -m unittest discover -s tests` runs 27 tests against local mock servers, with no network and
no spend, and never reads your real `.env`. They cover the Claude trim loop, polling and download, the exact
request payloads, the spend gate, that a paid job is submitted once and collected again after a dropped
connection instead of being bought twice, the audio-rejection path, voice lookup, that no key is written to disk, the
origin allowlist, cue routing, caption timing, the split screen, the 1080x1920 output, and voice matching (the
rebuilt voice's sound is checked to land where the video speaks, a laugh gives way when there is no room, and
re-recording runs only when asked for and its takes are dropped when they fit worse). The post-production step has
its own tests on synthetic frames (a crack filled, a stray speck removed, everything else left alone; the snow
layer; the cut; the module importing without numpy), and `finish --source` is tested end to end.

**Verified live (Dec 20, 2026):** the clips named under `previews/` are on the `workspace` branch only (`main` is code only), because they show the author's
real face and a cloned voice.

- Two 4-second probes of the *earlier* script ($0.3168 each): Muse accepted the face (`image_url` data URL) and the
  voice track (`audio_url` data URL), returned 720x1280 at 24 fps with audio, and followed the prompt closely.
- Cartesia rendered the new script in the Joe voice. Transcribing it back found the "Hmm." and the "Brr." and
  every scripted word except one the transcriber dropped ("it" in "Spot it", which is present in the audio). A
  transcriber does not write down a laugh, so that one is confirmed only indirectly: with the tag, the pause
  between "That pigeon?" and "He's a little suspicious." is filled with sound, and without it that pause is silent.
  Listen to `voice.mp3` to judge how natural the three sounds are.
- **Voice matching, on both real probe clips.** Laid over as it was, the Joe line started 0.17s to 0.27s after
  the video's own speech and fell further behind as the line went on. After matching, the finished audio measured
  0.02s and 0.01s from the video's own speech, with every phrase within 0.02s. This was a hard case: Muse had
  squeezed a 4.6-second line into the 4-second probe, so its last phrase plays at 140% speed.
  `previews/voice_match_test_joe_voice.mp4` is that result; judge the sound of it by ear.
- **A dress rehearsal of the new script.** A different Cartesia voice performed all 11 lines 10% to 30% faster,
  with different pauses and over background noise, as a stand-in for a Muse render. Every Joe line started within
  0.09s of the stand-in's. `finish` flagged the two places that were off, both human sounds: the phrase after the
  laugh in line 3 (0.23s) and the "brr" after line 8 (0.25s). 10 of 22 phrases needed 130% speed or more, which
  is why the prompt now asks Muse for the relaxed pace of the reference voice.
- Under the voice, the video's own sound measured 20 dB down and its steady background came through at the level
  of the real background (within about 2 dB), without following the voice.
- The whole `finish` step ran on stand-in footage (a probe clip looped to 30 seconds), and I inspected frames of
  the captions, the badge and the split screen (`previews/phone_layout_preview.jpg`).

**Rendered once (Dec 20, 2026, $2.376):** the full 30-second take of the new script ran end to end. Each world change
(day to night, snow, the void, the rooftop returning) landed, and the speaker kept the reference photo's look through
all of them. What that one take got wrong, and what `retouch` did about it (`retouch.json`, `muse_edit.mp4` and
`final_*_edit.mp4` in the run folder):

- **Muse said "Lights out." twice.** The voice step matches one of the two, so in the rebuilt-voice cut the other one
  was Muse's own voice. The finishing step does not follow a repeated line yet. **Fixed in the edit:** the first
  night shot (source frames 336 to 402, 2.79 s) is cut out, so there is one "Lights out." and the video is 27.2 s.
- The world changed 0.4 to 0.8 seconds *before* the command words (night before "Lights out.", snow before
  "Let it snow."). The rooftop also dissolved back during the last line rather than on "again", and the last frame
  does not match the first, so the loop is soft. **Not fixed, except the snow:** the night still arrives 0.4 s
  before "Lights out." and the loop is still soft. The video's own snow is faint until about 18.8 s of the source,
  just after the line, so a sky-only flake layer now fades in around "Let it snow.".
- Some frames draw one upper tooth right of centre chipped or missing, and a magenta flare patch sits on the hair
  when the sun is near the head. The tooth is repaired in two places (7.7 to 9.0 s of the source and, at night,
  20.25 to 23.4 s), including the dark V between it and its neighbour. Not repaired: the talking-mouth teeth at 9.0
  to 9.9 s (too blurry to improve safely), brief spots near 26.2 s and 29.5 s, and the hair flare. See `HANDOFF.md`.
- Voice matching on the full render: 24 phrases were moved (75% to 140% speed) and every line measured within
  0.25s of the video's own speech, apart from the repeated line above. On the edited video the worst is again 0.25s,
  on "Let it snow.", the line with the lowest match score. A loudness check of that line put the voice within 0.02s
  of the video's own speech, so the flag may be the measurement rather than the sync. Check it by eye;
  `final_native_edit.mp4` is the safe cut.

**Not verified yet:**

- Whether Muse performs the breath in and out on camera. The laugh showed as a smile at about 8.5s; the breaths
  were not checked.
- Whether Muse's own voice sounds enough like the reference voice, and how natural the matched voice sounds when it
  has to be sped up. Timing, pitch and loudness can be measured; a likeness and a tone have to be heard.
- The `@Image1` / `@Audio1` tags are inferred from the model page's `@Video1` example. They were accepted, which
  does not prove they were interpreted.

## Prompt ideas borrowed from Higgsfield (rewritten, none copied)

I read Higgsfield's public Muse Video 2 page, launch notes and prompting guides, not their gallery prompts. What
shaped `vlogkit/playbook.py`:

- Write a **shot list**, not a paragraph: timecoded beats, each with a start state and an end state.
- A reference image fixes **appearance only**. Motion, light and camera still have to be written.
- Tie emotion to a **visible action** (a held beat, a glance and back), not an adjective.
- Name **contact points** for hands. We avoid the problem by keeping hands out of frame.
- Their early tests flagged Muse as weak at action and object handling, and strong at acting and dialogue.
- Their effect gallery names (Lidar transition, World morphing, Selfception) inspired the reveal presets. I only
  saw the names, not their prompts.

The phone-native look (deep focus, real skin, handheld float, breathing exposure), the loop and the cue handling
are this project's own rules.

## Using faces and voices responsibly

- Use **your own face or a synthetic one**. Do not use anyone else's likeness without their permission.
- The voice should be **yours**. Cartesia expects the same.
- The video is a disclosure demo: it says out loud that it is AI, carries a visible `AI-GENERATED` badge from the
  admission onward, and notes it in the file's metadata. When you post, also switch on the platform's own
  AI-content label, since the first twelve seconds are meant to pass for real.

## Troubleshooting

| Symptom | Fix |
|---|---|
| `Setup problem: ... not set` | Fill `.env` (see `.env.example`; comments go on their own lines). |
| Probe or video exits with code 3 | The voice reference was rejected. Host `voice.mp3` at a public URL and pass `--audio-url`. |
| `Script is too long` | Shorten lines or pauses in `plan.json`, or raise `--duration`. |
| A change is missed or the face drifts | Run `critique`; copy `video_prompt.revised.txt` over `video_prompt.txt`; re-run `video`. |
| Captions feel early or late | Check `sync_report.json`; `--no-stt` falls back to the planned timeline. |
| Joe's voice sounds rushed in `final_joe.mp4` | The video spoke faster than the track (see the speeds `finish` prints). Post `final_native.mp4`, or slow the scene down in the prompt and render again. |
| Joe's voice is off the lips on one line | `sync_report.json` names the line. `--revoice` or `--dry-voice` change how it is rebuilt; re-running `finish` costs nothing at Muse. |
| `video` stops with HTTP 402 although you have credits | Nothing was charged. OpenRouter holds a job's estimated cost against a share of your balance while it renders, and the share is not published: a $2.40 render was refused with $4.75 of credits (Dec 20, 2026). Add credits at openrouter.ai/settings/credits or shorten the video, then run `video` again. |
| The render step stopped while Muse was still working | Run `python vlog.py video` again. The job is remembered in `video.job.json` and is collected, not bought again. Delete that file only if you want to abandon the job. |
| Any URL is refused | Keys are only sent to `openrouter.ai` (+ `eu.`/`us.`) and `api.cartesia.ai`. |

## Layout

```
vlog.py              CLI
vlogkit/playbook.py  prompting rules, cues, reveal presets, house script, schemas
vlogkit/claude.py    writer / script doctor / director / QA (via OpenRouter)
vlogkit/cartesia.py  voices, text-to-speech, speech-to-text
vlogkit/muse.py      submit / poll / download
vlogkit/align.py     word timing, captions, split-screen timing, fitting the voice to the lips
vlogkit/media.py     ffmpeg: voice assembly and rebuilding, sound mix, phone masters, captions
vlogkit/retouch.py   post-production repair: tooth zones, a cut, a snow layer (optional numpy + opencv-python)
vlogkit/pipeline.py  the steps
tests/               mock servers + tests            examples/   house plan + prompt
HANDOFF.md           state of the hero render and what to fix next (workspace branch)
retouch-prototypes/  the scratch scripts it grew out of (contact sheets, close-ups); need numpy + opencv-python (workspace branch)
inputs/ runs/ previews/   the author's photo, renders and clips (workspace branch only)
```
