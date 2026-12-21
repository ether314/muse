"""Character map of the notch area: T tooth, s silhouette-only (to be filled), # dark, l lip, . other; second map = fill alpha 0-9.
usage: charmap.py ZONE 'JSON overrides' x0 y0 x1 y1 frame frame ..."""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))   # the repo root
from vlogkit import retouch as rt
SS = rt.SS
zi, over = int(sys.argv[1]), json.loads(sys.argv[2]); bx0, by0, bx1, by1 = (int(v) for v in sys.argv[3:7]); want = [int(v) for v in sys.argv[7:]]
cfg = json.load(open("runs/20261220-060708-custom/retouch.json"))
zone = dict(cfg["zones"][zi]); zone.update(over); z = rt.check_zone(zone)
ks = list(range(z["k0"], z["k1"] + 1))
cap = cv2.VideoCapture("runs/20261220-060708-custom/muse_raw.mp4"); frames = {}; k = 0
while k <= z["k1"]:
    ok, f = cap.read()
    if not ok: break
    if k >= z["k0"]: frames[k] = f
    k += 1
T = rt.head_chain({k: cv2.cvtColor(frames[k], cv2.COLOR_BGR2GRAY) for k in ks}, z["ref"], z["k0"], z["k1"], tuple(z["box"]))
an = rt._analyse(frames, T, ks, z)
X0, Y0 = z["win"][0], z["win"][1]
for k in want:
    i = ks.index(k); patch, lip, tooth, dark = an[i][:4]; Sm = rt._vote(an, i, z)
    P, A = rt._overlay(patch, tooth, dark, lip, Sm, z)
    print(f"--- frame {k}   (x {bx0}..{bx1 - 1} across, y {by0}..{by1 - 1} down)      classes | fill alpha")
    for y in range(by0, by1):
        c1 = c2 = ""
        for x in range(bx0, bx1):
            iy, ix = int(round((y - Y0 + 0.5) * SS)), int(round((x - X0 + 0.5) * SS))
            c1 += "T" if tooth[iy, ix] else ("s" if Sm[iy, ix] else ("#" if dark[iy, ix] else ("l" if lip[iy, ix] else ".")))
            c2 += str(min(9, int(A[iy, ix] * 9.99)))
        print(f"{y:4d} {c1}   {c2}")
