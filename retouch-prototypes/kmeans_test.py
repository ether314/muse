"""Does a Lab k-means pull out the teeth?  kmeans_test.py VIDEO TRACK.json OUT.jpg frame ..."""
import json, sys
import cv2, numpy as np
video, track, out = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3]
want = sorted(int(v) for v in sys.argv[4:]); WW, HH = 120, 70; Z = 3
PAL = [(255, 0, 0), (0, 200, 0), (0, 0, 255), (0, 255, 255), (255, 0, 255), (255, 255, 0), (128, 128, 128)]
cap = cv2.VideoCapture(video); tiles = []; k = 0
while k <= want[-1]:
    ok, frame = cap.read()
    if not ok:
        break
    if k in want:
        cx, cy = track[str(k)]; H, W = frame.shape[:2]
        x0 = int(min(max(cx - WW / 2, 0), W - WW)); y0 = int(min(max(cy - HH / 2, 0), H - HH))
        roi = frame[y0:y0 + HH, x0:x0 + WW]
        lab = cv2.cvtColor(roi.astype(np.float32) / 255.0, cv2.COLOR_BGR2Lab).reshape(-1, 3)
        feat = np.column_stack([lab[:, 0], lab[:, 1] * 1.6, lab[:, 2] * 1.6]).astype(np.float32)
        crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.5)
        _, labels, centers = cv2.kmeans(feat, 6, None, crit, 3, cv2.KMEANS_PP_CENTERS)
        labels = labels.reshape(HH, WW)
        score = [centers[i, 0] - 1.6 * (centers[i, 1] / 1.6) for i in range(6)]
        order = np.argsort(score)[::-1]
        cmap = np.zeros((HH, WW, 3), np.uint8); tooth = np.zeros((HH, WW), np.uint8)
        for rank, c in enumerate(order):
            cmap[labels == c] = PAL[rank]
        tooth[labels == order[0]] = 255
        tooth[(labels == order[1]) & (score[order[1]] > score[order[0]] - 6)] = 160
        up = lambda im, m: cv2.resize(im, None, fx=Z, fy=Z, interpolation=m)
        tile = np.hstack([up(roi, cv2.INTER_CUBIC), up(cmap, cv2.INTER_NEAREST), up(cv2.cvtColor(tooth, cv2.COLOR_GRAY2BGR), cv2.INTER_NEAREST)])
        info = " ".join(f"{int(centers[c,0])}/{int(centers[c,1]/1.6)}/{int(centers[c,2]/1.6)}" for c in order[:3])
        cv2.putText(tile, f"f{k} {k/24:.2f}s top3 L/a/b: {info}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1, cv2.LINE_AA)
        tiles.append(tile)
    k += 1
cols = 2
rows = [np.hstack(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols]))) for i in range(0, len(tiles), cols)]
cv2.imwrite(out, np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(out)
