"""5x mouth close-ups with a coordinate grid: zoom5.py VIDEO TRACK.json OUT.jpg frame frame ..."""
import json, sys
import cv2, numpy as np
video, track, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
want = sorted(int(v) for v in sys.argv[4:]); Z = int(__import__("os").environ.get("Z", "5")); WW, HH = int(__import__("os").environ.get("WW", "110")), int(__import__("os").environ.get("HH", "64"))
cap = cv2.VideoCapture(video); tiles = []; k = 0
while k <= want[-1]:
    ok, frame = cap.read()
    if not ok:
        break
    if k in want:
        cx, cy = track[str(k)]; H, W = frame.shape[:2]
        x0 = int(min(max(cx - WW / 2, 0), W - WW)); y0 = int(min(max(cy - HH / 2, 0), H - HH))
        crop = cv2.resize(frame[y0:y0 + HH, x0:x0 + WW], None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
        for gx in range(0, WW, 10):
            cv2.line(crop, (gx * Z, 0), (gx * Z, HH * Z), (0, 255, 255) if gx % 50 == 0 else (90, 90, 90), 1)
            cv2.putText(crop, str(gx), (gx * Z + 2, HH * Z - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1, cv2.LINE_AA)
        for gy in range(0, HH, 10):
            cv2.line(crop, (0, gy * Z), (WW * Z, gy * Z), (90, 90, 90), 1)
            cv2.putText(crop, str(gy), (2, gy * Z + 12), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(crop, f"f{k} {k / 24:.2f}s  origin=({x0},{y0})", (6, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(crop)
    k += 1
cols = int(__import__("os").environ.get("COLS", "2"))
rows = [np.hstack(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90]); print(out)
