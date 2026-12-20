"""Follow the mouth through the whole clip with optical flow (no face model needed).
track.py VIDEO OUT.json SHEET.jpg seed_cx seed_cy [frame:cx:cy anchors...]"""
import json, sys
import cv2, numpy as np

video, out_json, sheet = sys.argv[1], sys.argv[2], sys.argv[3]
seed = (float(sys.argv[4]), float(sys.argv[5]))
anchors = {0: seed}
for spec in sys.argv[6:]:
    f, x, y = spec.split(":"); anchors[int(f)] = (float(x), float(y))

cap = cv2.VideoCapture(video)
grays = []
while True:
    ok, frame = cap.read()
    if not ok:
        break
    grays.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
cap.release()
n = len(grays); H, W = grays[0].shape
lk = dict(winSize=(25, 25), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))

def step(a, b, center):
    """Median motion of the nose-mouth-chin area from frame a to frame b."""
    cx, cy = center
    x0, x1 = int(max(cx - 110, 0)), int(min(cx + 110, W)); y0, y1 = int(max(cy - 150, 0)), int(min(cy + 90, H))
    mask = np.zeros_like(a); mask[y0:y1, x0:x1] = 255
    pts = cv2.goodFeaturesToTrack(a, maxCorners=120, qualityLevel=0.005, minDistance=5, mask=mask, blockSize=5)
    if pts is None or len(pts) < 8:
        return (0.0, 0.0), 0
    nxt, st, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None, **lk)
    back, st2, _ = cv2.calcOpticalFlowPyrLK(b, a, nxt, None, **lk)
    fb = np.linalg.norm((pts - back).reshape(-1, 2), axis=1)
    good = (st.ravel() == 1) & (st2.ravel() == 1) & (fb < 1.0)
    if good.sum() < 8:
        return (0.0, 0.0), int(good.sum())
    d = (nxt - pts).reshape(-1, 2)[good]
    return (float(np.median(d[:, 0])), float(np.median(d[:, 1]))), int(good.sum())

def run(start, stop, direction):
    pos, c = {start: anchors[start]}, anchors[start]
    k = start
    while k != stop:
        j = k + direction
        (dx, dy), good = step(grays[k], grays[j], c)
        c = (min(max(c[0] + dx, 0), W - 1), min(max(c[1] + dy, 0), H - 1))
        pos[j] = c; k = j
    return pos

keys = sorted(anchors)
track = {}
for a, b in zip(keys, keys[1:] + [None]):
    if b is None:
        track.update(run(a, n - 1, 1))
        break
    fwd, bwd = run(a, b, 1), run(b, a, -1)
    for k in range(a, b + 1):                       # blend the two passes: each is exact at its own anchor
        w = (k - a) / max(b - a, 1)
        track[k] = (fwd[k][0] * (1 - w) + bwd[k][0] * w, fwd[k][1] * (1 - w) + bwd[k][1] * w)
json.dump({str(k): [round(v[0], 2), round(v[1], 2)] for k, v in sorted(track.items())}, open(out_json, "w"))

# verification sheet: the mouth should sit in the middle of every crop
cap = cv2.VideoCapture(video); tiles = []; k = 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    if k % 15 == 0:
        cx, cy = track[k]
        x0, y0 = int(min(max(cx - 100, 0), W - 200)), int(min(max(cy - 70, 0), H - 140))
        crop = frame[y0:y0 + 140, x0:x0 + 200].copy()
        cv2.drawMarker(crop, (int(cx - x0), int(cy - y0)), (0, 255, 0), cv2.MARKER_CROSS, 10, 1)
        cv2.putText(crop, f"{k} {k / 24:.2f}s", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(crop)
    k += 1
rows = [np.hstack(tiles[i:i + 8] + [np.zeros_like(tiles[0])] * (8 - len(tiles[i:i + 8]))) for i in range(0, len(tiles), 8)]
cv2.imwrite(sheet, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88])
print("frames", n, "anchors", keys, "->", sheet)
