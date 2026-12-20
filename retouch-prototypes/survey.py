"""Dense mouth survey: survey.py VIDEO TRACK.json OUT_PREFIX STEP  -> sheets of 2x mouth crops."""
import json, sys
import cv2, numpy as np
video, track, prefix, step = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3], int(sys.argv[4])
cap = cv2.VideoCapture(video); tiles = []; k = 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    if k % step == 0:
        cx, cy = track[str(k)]
        H, W = frame.shape[:2]
        x0 = int(min(max(cx - 62, 0), W - 124)); y0 = int(min(max(cy - 44, 0), H - 76))
        crop = cv2.resize(frame[y0:y0 + 76, x0:x0 + 124], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
        cv2.putText(crop, f"{k} {k / 24:.2f}", (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (0, 0, 0), 3, cv2.LINE_AA)
        cv2.putText(crop, f"{k} {k / 24:.2f}", (3, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(crop)
    k += 1
cols, per = 10, 80
for s in range(0, len(tiles), per):
    part = tiles[s:s + per]
    rows = [np.hstack(part[i:i + cols] + [np.zeros_like(part[0])] * (cols - len(part[i:i + cols]))) for i in range(0, len(part), cols)]
    name = f"{prefix}_{s // per + 1}.jpg"
    cv2.imwrite(name, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(name, len(part))
