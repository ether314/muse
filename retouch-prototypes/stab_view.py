"""Head-stabilised close-ups in reference-frame coordinates.
env: REF K0 K1 BOX(x0,y0,x1,y1) WIN(x,y,w,h) Z COLS   usage: stab_view.py VIDEO OUT.jpg frame frame ..."""
import os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(sys.argv[0])))
import headtrack as ht
video, out = sys.argv[1], sys.argv[2]; want = [int(v) for v in sys.argv[3:]]
ref, k0, k1 = int(os.environ["REF"]), int(os.environ["K0"]), int(os.environ["K1"])
box = tuple(int(v) for v in os.environ["BOX"].split(",")); wx, wy, ww, wh = (int(v) for v in os.environ["WIN"].split(","))
Z = int(os.environ.get("Z", "6")); COLS = int(os.environ.get("COLS", "2"))
frames, grays = ht.load_grays(video, k0, k1)
T = ht.head_chain(grays, ref, k0, k1, box)
tiles = []
for k in want:
    inv = cv2.invertAffineTransform(T[k])
    stab = cv2.warpAffine(frames[k], inv, (frames[k].shape[1], frames[k].shape[0]), flags=cv2.INTER_CUBIC)
    crop = cv2.resize(stab[wy:wy + wh, wx:wx + ww], None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
    for gx in range(0, ww, 10):
        cv2.line(crop, (gx * Z, 0), (gx * Z, wh * Z), (0, 255, 255) if (gx + wx) % 50 == 0 else (110, 110, 110), 1)
        cv2.putText(crop, str(gx + wx), (gx * Z + 2, wh * Z - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
    for gy in range(0, wh, 5):
        cv2.line(crop, (0, gy * Z), (ww * Z, gy * Z), (110, 110, 110), 1)
        if gy % 10 == 0:
            cv2.putText(crop, str(gy + wy), (2, gy * Z + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
    shift = T[k][:, 2] - np.array([0, 0])
    cv2.putText(crop, f"f{k} {k / 24:.2f}s", (ww * Z // 2 - 40, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    tiles.append(crop)
rows = [np.hstack(tiles[i:i + COLS] + [np.zeros_like(tiles[0])] * (COLS - len(tiles[i:i + COLS]))) for i in range(0, len(tiles), COLS)]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
print(out, "scale/rot per frame:", [(k, round(float(np.hypot(T[k][0, 0], T[k][1, 0])), 3), round(float(np.degrees(np.arctan2(T[k][1, 0], T[k][0, 0]))), 2), [round(float(v), 1) for v in T[k][:, 2]]) for k in want][:9])
