"""Before/after close-ups: tooth_preview.py VIDEO TRACK.json OUT.jpg frame frame ..."""
import json, sys
import cv2, numpy as np
sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0].rsplit("\\", 1)[0])
import tooth

video, track, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
want = sorted(int(v) for v in sys.argv[4:])
cap = cv2.VideoCapture(video); tiles = []; k = 0
while want and k <= want[-1]:
    ok, frame = cap.read()
    if not ok:
        break
    if k in want:
        cx, cy = track[str(k)]
        fixed, painted = tooth.fill(frame, cx, cy)
        x0, y0 = tooth.region(frame.shape, cx, cy)
        pair = []
        for img in (frame, fixed):
            crop = img[y0 + 25:y0 + 145, x0 + 30:x0 + 210]
            pair.append(cv2.resize(crop, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_LANCZOS4))
        teeth = tooth.teeth_mask(frame[y0:y0 + tooth.RH, x0:x0 + tooth.RW])[0][25:145, 30:210].astype(np.uint8) * 255
        pair.append(cv2.cvtColor(cv2.resize(teeth, None, fx=2.5, fy=2.5, interpolation=cv2.INTER_NEAREST), cv2.COLOR_GRAY2BGR))
        tile = np.hstack(pair)
        cv2.putText(tile, f"frame {k}  {k / 24:.2f}s  painted {painted}px   (before | after | what counts as teeth)", (6, 18),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(tile)
    k += 1
cols = 2
rows = [np.hstack(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 90])
print(out, len(tiles))
