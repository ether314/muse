"""Rigid head tracking from the eyes/nose area (the mouth is excluded), chained frame to frame.
head_chain(grays, ref, k0, k1, box) -> {k: 2x3 matrix mapping reference-frame coords -> frame-k coords}"""
import cv2, numpy as np

LK = dict(winSize=(31, 31), maxLevel=4, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01))

def _h(M):
    return np.vstack([M, [0, 0, 1]])

def _step(a, b, M, box):
    """Similarity transform taking frame-a coords to frame-b coords, from features inside the (moved) box."""
    x0, y0, x1, y1 = box
    corners = np.array([[x0, y0, 1], [x1, y0, 1], [x1, y1, 1], [x0, y1, 1]], np.float32) @ M.T
    mask = np.zeros(a.shape, np.uint8)
    cv2.fillConvexPoly(mask, corners.astype(np.int32), 255)
    pts = cv2.goodFeaturesToTrack(a, maxCorners=200, qualityLevel=0.003, minDistance=6, mask=mask, blockSize=7)
    if pts is None or len(pts) < 10:
        return np.array([[1, 0, 0], [0, 1, 0]], np.float64)
    nxt, st, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None, **LK)
    back, st2, _ = cv2.calcOpticalFlowPyrLK(b, a, nxt, None, **LK)
    ok = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm((pts - back).reshape(-1, 2), axis=1) < 0.8)
    if ok.sum() < 8:
        return np.array([[1, 0, 0], [0, 1, 0]], np.float64)
    A, _ = cv2.estimateAffinePartial2D(pts[ok], nxt[ok], method=cv2.RANSAC, ransacReprojThreshold=1.2)
    return A if A is not None else np.array([[1, 0, 0], [0, 1, 0]], np.float64)

def head_chain(grays, ref, k0, k1, box):
    out = {ref: np.array([[1, 0, 0], [0, 1, 0]], np.float64)}
    M = out[ref]
    for k in range(ref, k1):                       # forward
        A = _step(grays[k], grays[k + 1], M, box)
        M = (_h(A) @ _h(M))[:2]; out[k + 1] = M
    M = out[ref]
    for k in range(ref, k0, -1):                   # backward
        A = _step(grays[k], grays[k - 1], M, box)
        M = (_h(A) @ _h(M))[:2]; out[k - 1] = M
    return out

def load_grays(video, k0, k1):
    cap = cv2.VideoCapture(video); cap.set(cv2.CAP_PROP_POS_FRAMES, k0); frames = {}; grays = {}
    for k in range(k0, k1 + 1):
        ok, f = cap.read()
        if not ok:
            break
        frames[k] = f; grays[k] = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    cap.release()
    return frames, grays
