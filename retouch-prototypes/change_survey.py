"""How much does the repair change each frame?  usage: survey2.py ZONE 'JSON overrides'
Prints, per frame of the zone, the number of window pixels that change by more than 10 levels (summed over channels / 3)."""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))   # the repo root
from vlogkit import retouch as rt
zi, over = int(sys.argv[1]), json.loads(sys.argv[2])
cfg = json.load(open("runs/20261220-060708-custom/retouch.json"))
zone = dict(cfg["zones"][zi]); zone.update(over); z = rt.check_zone(zone)
ks = list(range(z["k0"], z["k1"] + 1))
cap = cv2.VideoCapture("runs/20261220-060708-custom/muse_raw.mp4"); frames = {}; k = 0
while k <= z["k1"]:
    ok, f = cap.read()
    if not ok: break
    if k >= z["k0"]: frames[k] = f
    k += 1
out = rt.repair_zone(frames, z)
row = []
for k in ks:   # the window moves with the head, so count over the whole frame (nothing else is touched)
    d = np.abs(frames[k].astype(np.int16) - out[k].astype(np.int16)).mean(axis=2)
    row.append((k, int((d > 10).sum()), float(d.mean())))
line = ""
for k, n, m in row:
    line += f"{k}:{n} "
    if len(line) > 110:
        print(line); line = ""
print(line)
