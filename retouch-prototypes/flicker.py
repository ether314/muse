"""Frame-to-frame change of the mouth window, raw vs edit (mean abs difference of consecutive head-locked patches).  usage: flicker.py"""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))   # the repo root
from vlogkit import retouch as rt
RUN = "runs/20261220-060708-custom/"
cfg = json.load(open(RUN + "retouch.json"))


def read_range(path, a, b):
    cap = cv2.VideoCapture(path); cap.set(cv2.CAP_PROP_POS_FRAMES, a); fr = {}
    for k in range(a, b + 1):
        ok, f = cap.read()
        if not ok: break
        fr[k] = f
    cap.release(); return fr


for zi, name in ((0, "day   zone A"), (1, "night zone C")):
    z = rt.check_zone(cfg["zones"][zi])
    ks = list(range(z["k0"], z["k1"] + 1)); off = 67 if z["k0"] >= 403 else 0
    raw = read_range(RUN + "muse_raw.mp4", z["k0"], z["k1"])
    edit = read_range(RUN + "muse_edit.mp4", z["k0"] - off, z["k1"] - off)
    T = rt.head_chain({k: cv2.cvtColor(raw[k], cv2.COLOR_BGR2GRAY) for k in ks}, z["ref"], z["k0"], z["k1"], tuple(z["box"]))
    pr = {k: rt._patch(raw[k], T[k], z).astype(np.float32) for k in ks}
    pe = {k: rt._patch(edit[k - off], T[k], z).astype(np.float32) for k in ks}
    wide = rt._rect(z, z["wide"])
    res = {}
    for label, p in (("raw", pr), ("edit", pe)):
        win = np.mean([np.abs(p[k + 1] - p[k]).mean() for k in ks[:-1]])
        wd = np.mean([np.abs(p[k + 1] - p[k])[wide].mean() for k in ks[:-1]])
        worst = max(np.abs(p[k + 1] - p[k])[wide].mean() for k in ks[:-1])
        res[label] = (win, wd, worst)
    print(f"{name} frames {z['k0']}-{z['k1']}:  window  raw {res['raw'][0]:.2f} -> edit {res['edit'][0]:.2f}   |   repaired rect  raw {res['raw'][1]:.2f} -> edit {res['edit'][1]:.2f}  (worst pair raw {res['raw'][2]:.1f} -> edit {res['edit'][2]:.1f})")
