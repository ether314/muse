"""Regularise one odd tooth inside a head-locked box.  The tooth pixels are masked, their convex hull is taken
(it drops spikes and bridges notches) and only the pixels inside the hull that are not tooth are filled, with the
colour of the nearby tooth pixels, so the tooth keeps its own shading but gets a clean outline."""
import cv2, numpy as np

def tooth_overlay(stab, rect, a_max=22.0, l_min=22.0, sigma=3.2, min_px=25, soften=0.7):
    x0, y0, x1, y1 = rect
    roi = stab[y0:y1, x0:x1]
    lab = cv2.cvtColor(roi.astype(np.float32) / 255.0, cv2.COLOR_BGR2Lab)
    keep = ((lab[..., 1] < a_max) & (lab[..., 0] > l_min)).astype(np.uint8)
    keep = cv2.morphologyEx(keep, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
    n, labels, stats, _ = cv2.connectedComponentsWithStats(keep, connectivity=8)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] < 6:
            keep[labels == i] = 0
    if keep.sum() < min_px:
        return None, None
    hull = cv2.convexHull(cv2.findNonZero(keep))
    shape = np.zeros_like(keep)
    cv2.fillConvexPoly(shape, hull, 1)
    notch = (shape == 1) & (keep == 0)
    if not notch.any():
        return None, None
    f = roi.astype(np.float32); k = keep.astype(np.float32)
    num = cv2.GaussianBlur(f * k[..., None], (0, 0), sigma); den = cv2.GaussianBlur(k, (0, 0), sigma)[..., None]
    fill = num / np.maximum(den, 1e-3)
    colour = np.where(notch[..., None], fill, f)
    alpha = cv2.GaussianBlur(shape.astype(np.float32), (0, 0), soften)
    alpha = np.where(shape > 0, 1.0, alpha * 0.0)                 # stay inside the hull: its outer edge keeps the shadow
    alpha = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), soften) * (cv2.dilate(shape, np.ones((3, 3), np.uint8)) > 0)
    over = np.zeros(stab.shape, np.float32); a = np.zeros(stab.shape[:2], np.float32)
    over[y0:y1, x0:x1] = colour; a[y0:y1, x0:x1] = alpha
    return over, a

def apply(frame, T, over, alpha, strength=1.0):
    h, w = frame.shape[:2]
    o = cv2.warpAffine(over, T, (w, h), flags=cv2.INTER_LINEAR)
    a = cv2.warpAffine(alpha, T, (w, h), flags=cv2.INTER_LINEAR)[..., None] * strength
    return np.clip(frame.astype(np.float32) * (1 - a) + o * a, 0, 255).astype(np.uint8)
