"""Sequence sheet: raw above repaired for many frames, at RS x the real pixel size.
usage: tooth_sheet.py ZONE 'JSON overrides' OUT.jpg frame frame ..     env: RS (default 4) COLS (default 6)"""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))   # the repo root
from vlogkit import retouch as rt

SS = rt.SS
RS, COLS = int(os.environ.get("RS", "4")), int(os.environ.get("COLS", "6"))
zi, over, out = int(sys.argv[1]), json.loads(sys.argv[2]), sys.argv[3]
want = [int(v) for v in sys.argv[4:]]
cfg = json.load(open("runs/20261220-060708-custom/retouch.json"))
zone = dict(cfg["zones"][zi]); zone.update(over); z = rt.check_zone(zone)
ks = list(range(z["k0"], z["k1"] + 1))
cap = cv2.VideoCapture("runs/20261220-060708-custom/muse_raw.mp4"); frames = {}; k = 0
while k <= z["k1"]:
    ok, f = cap.read()
    if not ok:
        break
    if k >= z["k0"]:
        frames[k] = f
    k += 1
T = rt.head_chain({k: cv2.cvtColor(frames[k], cv2.COLOR_BGR2GRAY) for k in ks}, z["ref"], z["k0"], z["k1"], tuple(z["box"]))
fixed = rt.repair_zone(frames, zone, T)


def real(patch):
    h, w = patch.shape[:2]
    return patch if RS == SS else cv2.resize(patch, (w * RS // SS, h * RS // SS), interpolation=cv2.INTER_AREA)


tiles = []
for k in want:
    a, b = real(rt._patch(frames[k], T[k], z)).copy(), real(rt._patch(fixed[k], T[k], z)).copy()
    for t, txt in ((a, f"{k}"), (b, f"{k} fixed")):
        cv2.putText(t, txt, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(t, txt, (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
    tiles.append(np.vstack([a, np.full((3, a.shape[1], 3), 255, np.uint8), b]))
rows = []
for i in range(0, len(tiles), COLS):
    row = tiles[i:i + COLS]
    while len(row) < COLS:
        row.append(np.zeros_like(tiles[0]))
    sep = np.zeros((tiles[0].shape[0], 3, 3), np.uint8)
    rows.append(np.hstack([x for t in row for x in (t, sep)]))
    rows.append(np.zeros((5, rows[-1].shape[1], 3), np.uint8))
img = np.vstack(rows)
cv2.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 92])
print("wrote", out, img.shape)
