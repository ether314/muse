"""What the render says and when, next to the voice track, and how the Joe voice was fitted."""
import json, pathlib, sys
from vlogkit import align, media

run = pathlib.Path(sys.argv[1])
plan = json.loads((run / "plan.json").read_text(encoding="utf-8"))
spans = {s["id"]: s for s in json.loads((run / "timings.json").read_text(encoding="utf-8"))["spans"]}
report = json.loads((run / "sync_report.json").read_text(encoding="utf-8"))
print({k: v for k, v in report.items() if k not in ("lines", "pieces", "captions", "words")})

def words(label, wav):
    raw = json.loads(next(run.glob(f"heard_{label}_*.json")).read_text(encoding="utf-8"))
    return align.align(plan, align.snap_to_sound(raw, *media.sound_levels(run / wav)))[0]

vw = words("video", "stt_video.wav")
rows = {r["line_id"]: r for r in report["lines"]}
for line in plan["lines"]:
    lid = line["id"]; v = [w for w in vw if w["line_id"] == lid]; s = spans[lid]; r = rows.get(lid, {})
    ps = [p for p in report["pieces"] if p["line_id"] == lid]
    said = " ".join(f"{w['word']}@{w['start']:.2f}{'' if w['heard'] else '?'}" for w in v)
    print(f"\nline {lid:>2}: video {v[0]['start']:5.2f}-{v[-1]['end']:5.2f} ({v[-1]['end'] - v[0]['start']:.2f}s) | track {s['start']:5.2f}-{s['end']:5.2f} ({s['end'] - s['start']:.2f}s)"
          f" | joe offset {r.get('offset')} match {r.get('match')}")
    print("   ", said)
    print("    joe:", "; ".join(f"'{p['text']}' at {p['onset']:.2f} x{p['tempo']:.2f}" + (" guessed" if p["guessed"] else "") + (f" cut {p['cut']:.2f}" if p["cut"] > 0.02 else "") for p in ps))
    for ph in r.get("phrases", []):
        print(f"      phrase '{ph['text']}': offset {ph['offset']:+.2f} match {ph['match']}")
