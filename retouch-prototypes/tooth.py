"""Close dark gaps in a row of teeth, inside a tracked mouth region."""
import cv2, numpy as np

RW, RH = 240, 170          # mouth region around the tracked point
MAX_GAP, MIN_GAP = 20, 3   # pixels: wider is the open mouth itself, narrower is the natural line between two teeth


def region(shape, cx, cy):
    H, W = shape[:2]
    x0 = int(min(max(cx - RW / 2, 0), W - RW)); y0 = int(min(max(cy - RH / 2, 0), H - RH))
    return x0, y0


def teeth_mask(roi):
    """Teeth are whiter than skin (more green for the same red) and about as bright as it."""
    b, g, r = (roi[..., k].astype(np.float32) for k in range(3))
    y = 0.114 * b + 0.587 * g + 0.299 * r
    ratio = g / (r + 1.0)
    lit = y > np.percentile(y, 50)
    skin_ratio, skin_y = float(np.median(ratio[lit])), float(np.median(y[lit]))
    teeth = (ratio > skin_ratio + 0.06) & (y > 0.55 * skin_y) & (y < 250)
    teeth = cv2.morphologyEx(teeth.astype(np.uint8), cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    count, labels, stats, centers = cv2.connectedComponentsWithStats(teeth, connectivity=8)
    keep = np.zeros_like(teeth)
    for k in range(1, count):
        x, yy, w, h, area = stats[k]
        cx, cy = centers[k]
        if area >= 12 and abs(cx - RW / 2) < 85 and abs(cy - RH / 2) < 50:
            keep[labels == k] = 1
    lip = (ratio < skin_ratio - 0.05) & (y > 0.3 * skin_y) & ((r - g) > 14)
    return keep.astype(bool), lip, y, skin_y


def fill(frame, cx, cy, strength=1.0):
    """Returns (frame with gaps in the teeth closed, number of pixels painted)."""
    x0, y0 = region(frame.shape, cx, cy)
    roi = frame[y0:y0 + RH, x0:x0 + RW]
    teeth, lip, y, skin_y = teeth_mask(roi)
    if teeth.sum() < 60:
        return frame, 0
    out = roi.astype(np.float32).copy()
    alpha = np.zeros(roi.shape[:2], np.float32)
    paint = np.zeros_like(out)
    for row in range(RH):
        line = teeth[row]
        if line.sum() < 6:
            continue
        xs = np.flatnonzero(line)
        runs = np.split(xs, np.flatnonzero(np.diff(xs) > 1) + 1)          # runs of tooth pixels in this row
        for left, right in zip(runs, runs[1:]):
            a, b = left[-1] + 1, right[0]                                  # the gap is [a, b)
            width = b - a
            if not (MIN_GAP <= width <= MAX_GAP) or len(left) < 3 or len(right) < 3:
                continue
            gap_y = y[row, a:b]
            side = min(float(y[row, left[-3:]].mean()), float(y[row, right[:3]].mean()))
            if np.mean(gap_y < 0.72 * side) < 0.6 or np.mean(lip[row, a:b]) > 0.25:
                continue                                                    # not a dark hole: lips, tongue or gum
            ca = roi[row, left[-min(len(left), 4):-1 if len(left) > 1 else None]].astype(np.float32).mean(axis=0)
            cb = roi[row, right[1 if len(right) > 1 else 0:4]].astype(np.float32).mean(axis=0)
            t = (np.arange(width, dtype=np.float32) + 0.5) / width
            paint[row, a:b] = ca[None, :] * (1 - t[:, None]) + cb[None, :] * t[:, None]
            alpha[row, a:b] = 1.0
    if alpha.sum() < 6:
        return frame, 0
    # keep only painted areas at least two rows tall: a real gap spans the height of a tooth
    tall = cv2.morphologyEx(alpha, cv2.MORPH_OPEN, np.ones((2, 1), np.uint8))
    alpha = tall
    if alpha.sum() < 6:
        return frame, 0
    grain = np.random.default_rng(int(cx * 7 + cy * 13)).normal(0, 1.6, paint.shape).astype(np.float32)
    soft = cv2.GaussianBlur(alpha, (0, 0), 0.7) * strength
    soft = np.clip(soft, 0, 1)[..., None]
    mixed = out * (1 - soft) + (paint + grain) * soft
    mixed = np.where(alpha[..., None] > 0, mixed, out * (1 - soft * 0.0) )   # never touch pixels outside a gap
    result = frame.copy()
    result[y0:y0 + RH, x0:x0 + RW] = np.clip(mixed, 0, 255).astype(np.uint8)
    return result, int(alpha.sum())
