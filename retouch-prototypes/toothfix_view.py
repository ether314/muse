"""Before | after in head-stabilised coords. env: REF K0 K1 BOX RECT WIN Z   usage: toothfix_view.py VIDEO OUT.jpg frame ..."""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
import headtrack as ht, toothfix as tf
video, out = sys.argv[1], sys.argv[2]; want = [int(v) for v in sys.argv[3:]]
ref, k0, k1 = int(os.environ["REF"]), int(os.environ["K0"]), int(os.environ["K1"])
box = tuple(int(v) for v in os.environ["BOX"].split(",")); rect = tuple(int(v) for v in os.environ["RECT"].split(","))
wx, wy, ww, wh = (int(v) for v in os.environ["WIN"].split(",")); Z = int(os.environ.get("Z", "6"))
kw = {k: float(v) for k, v in (kv.split("=") for kv in os.environ.get("KW", "").split(",") if kv)}
frames, grays = ht.load_grays(video, k0, k1)
T = ht.head_chain(grays, ref, k0, k1, box)
tiles = []
for k in want:
    inv = cv2.invertAffineTransform(T[k]); h, w = frames[k].shape[:2]
    stab = cv2.warpAffine(frames[k], inv, (w, h), flags=cv2.INTER_CUBIC)
    over, a = tf.tooth_overlay(stab, rect, **kw)
    fixed_frame = tf.apply(frames[k], T[k], over, a) if over is not None else frames[k]
    stab2 = cv2.warpAffine(fixed_frame, inv, (w, h), flags=cv2.INTER_CUBIC)
    pair = []
    for im in (stab, stab2):
        crop = cv2.resize(im[wy:wy + wh, wx:wx + ww], None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
        cv2.rectangle(crop, ((rect[0] - wx) * Z, (rect[1] - wy) * Z), ((rect[2] - wx) * Z, (rect[3] - wy) * Z), (0, 255, 255), 1)
        pair.append(crop)
    tile = np.hstack(pair)
    cv2.putText(tile, f"f{k} {k / 24:.2f}s  before | after", (8, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 1, cv2.LINE_AA)
    tiles.append(tile)
cv2.imwrite(out, np.vstack(tiles), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out)
