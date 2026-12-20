"""Close-ups positioned relative to the tracked mouth point; grid labels are track-relative (dx, dy).
env: OX OY WW HH Z COLS     usage: zoomrel.py VIDEO TRACK.json OUT.jpg frame frame ..."""
import json, os, sys
import cv2, numpy as np
video, track, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
want = sorted(int(v) for v in sys.argv[4:])
OX, OY, WW, HH = (int(os.environ[k]) for k in ("OX", "OY", "WW", "HH")); Z = int(os.environ.get("Z", "6")); COLS = int(os.environ.get("COLS", "2"))
cap = cv2.VideoCapture(video); tiles = []; k = 0
while k <= want[-1]:
    ok, frame = cap.read()
    if not ok:
        break
    if k in want:
        cx, cy = track[str(k)]; x0 = int(round(cx + OX)); y0 = int(round(cy + OY))
        crop = cv2.resize(frame[y0:y0 + HH, x0:x0 + WW], None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
        for gx in range(0, WW, 10):
            col = (0, 255, 255) if (gx + OX) % 50 == 0 else (110, 110, 110)
            cv2.line(crop, (gx * Z, 0), (gx * Z, HH * Z), col, 1)
            cv2.putText(crop, str(gx + OX), (gx * Z + 2, HH * Z - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
        for gy in range(0, HH, 5):
            cv2.line(crop, (0, gy * Z), (WW * Z, gy * Z), (110, 110, 110), 1)
            if gy % 10 == 0:
                cv2.putText(crop, str(gy + OY), (2, gy * Z + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(crop, f"f{k} {k / 24:.2f}s track=({cx:.0f},{cy:.0f})", (WW * Z // 2 - 90, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(crop)
    k += 1
rows = [np.hstack(tiles[i:i + COLS] + [np.zeros_like(tiles[0])] * (COLS - len(tiles[i:i + COLS]))) for i in range(0, len(tiles), COLS)]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out)
