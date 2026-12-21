"""Post-production repair of a finished render, without a new Muse call.

Muse sometimes renders a tooth with a ragged outline or a black "missing tooth" gap.  The repair tracks the head
rigidly (the mouth is excluded from the tracking), looks at the mouth in head-locked coordinates, regularises the
odd tooth's silhouette over a few frames and blends a clean version back into the frame.  Everything is driven by
a small "zone" description (frame range, tracking box, rectangles), so it is not tied to one render.

numpy and opencv-python are optional: the core pipeline stays at "requests + ffmpeg", and they are imported only
when a retouch is actually run.
"""
from __future__ import annotations

from pathlib import Path

SS = 4                      # supersampling inside the mouth window

DEFAULTS = {
    "a_max": 22.0, "l_min": 24.0, "b_min": -99.0,     # Lab limits of a tooth pixel
    "lip_a": 30.0, "dark_l": 18.0,                    # lip if a* above this; dark cavity if L* below this
    "rc": 2.5, "ro": 2.0, "rn": 3.5,                  # closing, opening and notch-bridging radii (px)
    "sig": 1.0, "feather": 0.7,                       # silhouette blur and blend feather (px)
    "st": 2.5, "sd": 1.8, "ss": 1.1, "ws": 0.85,      # tooth / cavity colour spread, surface smoothing and its weight
    "shade": 0.82, "shade_x": 0.0,                    # bridged pixels left of shade_x are shaded by this factor
    "temporal": 2, "ramp": 3,                         # silhouette window (+- frames) and fade-in/out frames
}
REQUIRED = ("ref", "k0", "k1", "box", "win", "wide", "notch", "odd", "smooth")


def _libs():
    try:
        import cv2
        import numpy as np
    except ImportError as exc:
        raise RuntimeError("Retouching needs numpy and opencv-python: pip install numpy opencv-python") from exc
    return cv2, np


def check_zone(zone: dict) -> dict:
    """Return the zone with defaults filled in, or raise ValueError naming the missing key."""
    for key in REQUIRED:
        if key not in zone:
            raise ValueError(f"retouch zone is missing '{key}'")
    z = dict(DEFAULTS)
    z.update(zone)
    if not z["k0"] <= z["ref"] <= z["k1"]:
        raise ValueError("retouch zone: ref must lie between k0 and k1")
    return z


# ---------------------------------------------------------------- head tracking

_LK = dict(winSize=(31, 31), maxLevel=4)


def _h(M):
    _, np = _libs()
    return np.vstack([M, [0, 0, 1]])


def _step(a, b, M, box):
    """Similarity transform taking frame-a coordinates to frame-b coordinates, from features inside the moved box."""
    cv2, np = _libs()
    ident = np.array([[1, 0, 0], [0, 1, 0]], np.float64)
    x0, y0, x1, y1 = box
    corners = np.array([[x0, y0, 1], [x1, y0, 1], [x1, y1, 1], [x0, y1, 1]], np.float32) @ M.T
    mask = np.zeros(a.shape, np.uint8)
    cv2.fillConvexPoly(mask, corners.astype(np.int32), 255)
    pts = cv2.goodFeaturesToTrack(a, maxCorners=200, qualityLevel=0.003, minDistance=6, mask=mask, blockSize=7)
    if pts is None or len(pts) < 10:
        return ident
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 40, 0.01)
    nxt, st, _ = cv2.calcOpticalFlowPyrLK(a, b, pts, None, criteria=crit, **_LK)
    back, st2, _ = cv2.calcOpticalFlowPyrLK(b, a, nxt, None, criteria=crit, **_LK)
    ok = (st.ravel() == 1) & (st2.ravel() == 1) & (np.linalg.norm((pts - back).reshape(-1, 2), axis=1) < 0.8)
    if ok.sum() < 8:
        return ident
    A, _ = cv2.estimateAffinePartial2D(pts[ok], nxt[ok], method=cv2.RANSAC, ransacReprojThreshold=1.2)
    return A if A is not None else ident


def head_chain(grays: dict, ref: int, k0: int, k1: int, box) -> dict:
    """{k: 2x3 matrix mapping reference-frame coordinates to frame-k coordinates}, chained frame to frame."""
    _, np = _libs()
    out = {ref: np.array([[1, 0, 0], [0, 1, 0]], np.float64)}
    M = out[ref]
    for k in range(ref, k1):
        M = (_h(_step(grays[k], grays[k + 1], M, box)) @ _h(M))[:2]
        out[k + 1] = M
    M = out[ref]
    for k in range(ref, k0, -1):
        M = (_h(_step(grays[k], grays[k - 1], M, box)) @ _h(M))[:2]
        out[k - 1] = M
    return out


# ---------------------------------------------------------------- tooth repair

def _rect(z, r):
    _, np = _libs()
    X0, Y0, X1, Y1 = z["win"]
    m = np.zeros(((Y1 - Y0) * SS, (X1 - X0) * SS), bool)
    x0, y0, x1, y1 = r
    m[int(round((y0 - Y0) * SS)):int(round((y1 - Y0) * SS)), int(round((x0 - X0) * SS)):int(round((x1 - X0) * SS))] = True
    return m


def _se(r):
    cv2, _ = _libs()
    n = max(1, int(round(r * SS)))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * n + 1, 2 * n + 1))


def _patch(frame, Tk, z):
    """The mouth window cut out of a frame in head-locked coordinates, supersampled SS times."""
    cv2, np = _libs()
    X0, Y0, X1, Y1 = z["win"]
    A = np.array([[1.0 / SS, 0, X0], [0, 1.0 / SS, Y0], [0, 0, 1]], np.float64)
    M = (np.vstack([Tk, [0, 0, 1]]) @ A)[:2]
    return cv2.warpAffine(frame, M, ((X1 - X0) * SS, (Y1 - Y0) * SS), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)


def _classify(patch, z):
    cv2, np = _libs()
    lab = cv2.cvtColor(patch.astype(np.float32) / 255.0, cv2.COLOR_BGR2Lab)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    lip = a > z["lip_a"]
    tooth = (a < z["a_max"]) & (L > z["l_min"]) & (b > z["b_min"]) & ~lip
    dark = (L < z["dark_l"]) & ~tooth & ~lip
    return lip, tooth, dark


def _silhouette(tooth, z):
    """A clean tooth outline: gaps closed, spikes opened away, holes filled, edge softened."""
    cv2, np = _libs()
    m = (tooth & _rect(z, z["wide"])).astype(np.uint8)
    base = cv2.morphologyEx(m, cv2.MORPH_CLOSE, _se(z["rc"]))
    bridge = cv2.morphologyEx(m, cv2.MORPH_CLOSE, _se(z["rn"]))
    m = base | (bridge & _rect(z, z["notch"]).astype(np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, _se(z["ro"]))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    if n > 1:
        m = (lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8)
    inv = (1 - m).astype(np.uint8)
    h, w = m.shape
    cv2.floodFill(inv, np.zeros((h + 2, w + 2), np.uint8), (0, 0), 2)
    m = m | (inv == 1).astype(np.uint8)
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), z["sig"] * SS)


def _spread(f, mask, sigma):
    """Colour of the masked pixels spread to their surroundings (normalised convolution), and its weight."""
    cv2, np = _libs()
    k = mask.astype(np.float32)
    num = cv2.GaussianBlur(f * k[..., None], (0, 0), sigma)
    den = cv2.GaussianBlur(k, (0, 0), sigma)
    return num / np.maximum(den[..., None], 1e-3), den


def _overlay(patch, tooth, dark, lip, S, z):
    """Premultiplied replacement colour and alpha in window coordinates, layered smooth -> add -> remove."""
    cv2, np = _libs()
    f = patch.astype(np.float32)
    roi_a, roi_r, roi_s = _rect(z, z["wide"]), _rect(z, z["odd"]), _rect(z, z["smooth"])
    tcol, tden = _spread(f, tooth & roi_a, z["st"] * SS)
    scol, sden = _spread(f, tooth & roi_a, z["ss"] * SS)
    dcol, dden = _spread(f, dark, z["sd"] * SS)
    X0 = z["win"][0]
    gx = X0 + (np.arange(patch.shape[1]) + 0.5) / SS
    shade = np.where(gx[None, :] < z["shade_x"], z["shade"], 1.0).astype(np.float32)[..., None]
    add = S & ~tooth & ~lip & roi_a & (tden > 0.03)
    rem = tooth & ~S & roi_r
    sm = S & tooth & roi_s & (sden > 0.05)

    def soft(m):
        return np.clip(cv2.GaussianBlur(m.astype(np.float32), (0, 0), z["feather"] * SS), 0, 1)

    asm, aa = soft(sm) * z["ws"], soft(add)
    ar = np.where(dden > 0.03, soft(rem), 0)
    P = scol * asm[..., None]
    A = asm.copy()
    P = P * (1 - aa[..., None]) + tcol * shade * aa[..., None]
    A = A + aa * (1 - A)
    P = P * (1 - ar[..., None]) + dcol * ar[..., None]
    A = A + ar * (1 - A)
    return P, A


def _to_frame(frame, Tk, P, A, z, strength):
    cv2, np = _libs()
    X0, Y0, X1, Y1 = z["win"]
    size = (X1 - X0, Y1 - Y0)
    pre = cv2.resize(P, size, interpolation=cv2.INTER_AREA)
    a = cv2.resize(A, size, interpolation=cv2.INTER_AREA)
    F = (np.vstack([Tk, [0, 0, 1]]) @ np.array([[1, 0, X0], [0, 1, Y0], [0, 0, 1]], np.float64))[:2]
    h, w = frame.shape[:2]
    pw = cv2.warpAffine(pre, F, (w, h), flags=cv2.INTER_LINEAR)
    aw = cv2.warpAffine(a, F, (w, h), flags=cv2.INTER_LINEAR)[..., None]
    out = frame.astype(np.float32) * (1 - aw * strength) + pw * strength
    return np.clip(out, 0, 255).astype(np.uint8)


def repair_zone(frames: dict, zone: dict, T: dict | None = None) -> dict:
    """Repair one zone.  frames maps frame index -> BGR image and must cover zone k0..k1.
    Returns {k: repaired frame} for k0..k1 (frames outside the fade-in/out are fully repaired)."""
    cv2, np = _libs()
    z = check_zone(zone)
    ks = list(range(z["k0"], z["k1"] + 1))
    missing = [k for k in ks if k not in frames]
    if missing:
        raise ValueError(f"retouch zone needs frames {missing[0]}..{missing[-1]}")
    if T is None:
        grays = {k: cv2.cvtColor(frames[k], cv2.COLOR_BGR2GRAY) for k in ks}
        T = head_chain(grays, z["ref"], z["k0"], z["k1"], tuple(z["box"]))
    an = {}
    for k in ks:
        patch = _patch(frames[k], T[k], z)
        lip, tooth, dark = _classify(patch, z)
        an[k] = (patch, lip, tooth, dark, _silhouette(tooth, z))
    out = {}
    for i, k in enumerate(ks):
        lo, hi = max(0, i - z["temporal"]), min(len(ks), i + z["temporal"] + 1)
        S = np.mean([an[ks[j]][4] for j in range(lo, hi)], axis=0) > 0.5
        patch, lip, tooth, dark, _ = an[k]
        P, A = _overlay(patch, tooth, dark, lip, S, z)
        strength = min(1.0, (min(i, len(ks) - 1 - i) + 1) / float(max(1, z["ramp"])))
        out[k] = _to_frame(frames[k], T[k], P, A, z, strength)
    return out


# ---------------------------------------------------------------- falling snow

def _smooth(x):
    _, np = _libs()
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


class Snow:
    """A deterministic layer of falling flakes in three depth buckets (fine, medium, out-of-focus), faded in
    and out with the scene.  It is added on top of whatever snow the video already has.  The fine and medium
    flakes fall behind the speaker, so they are shown only over the (blue) sky and buildings; the few
    out-of-focus ones fall in front of everything."""

    BUCKETS = (  # (share of flakes, thickness, streak scale, blur sigma, alpha range, speed px/s, behind the speaker)
        (0.76, 1, 0.9, 0.60, (0.22, 0.45), (55, 115), True),
        (0.22, 2, 0.9, 0.85, (0.30, 0.55), (130, 210), True),
        (0.02, 0, 0.0, 2.60, (0.14, 0.24), (260, 380), False),
    )

    def __init__(self, width, height, fps, *, start, end, fade_in=1.2, fade_out=0.8, count=230, strength=1.0,
                 tilt=0.4, seed=7, sky=(14.0, 34.0)):
        _, np = _libs()
        self.w, self.h, self.fps = int(width), int(height), float(fps)
        self.start, self.end, self.fade_in, self.fade_out = float(start), float(end), float(fade_in), float(fade_out)
        self.strength, self.sky = float(strength), tuple(sky)
        rng = np.random.default_rng(seed)
        self.flakes = []
        pad = 40.0
        for share, thick, streak, sigma, (a_lo, a_hi), (v_lo, v_hi), behind in self.BUCKETS:
            n = max(2, int(round(count * share)))
            vy = rng.uniform(v_lo, v_hi, n)
            self.flakes.append(dict(
                thick=thick, streak=streak, sigma=sigma, pad=pad, behind=behind,
                x0=rng.uniform(-pad, self.w + pad + tilt * self.h, n), y0=rng.uniform(0, self.h + 2 * pad, n),
                vy=vy, alpha=rng.uniform(a_lo, a_hi, n),
                sway=rng.uniform(2.0, 9.0, n) * (1 + v_lo / 100.0), w=rng.uniform(0.8, 2.2, n),
                ph=rng.uniform(0, 6.2832, n), wind=-vy * tilt * rng.uniform(0.8, 1.2, n),
                size=rng.uniform(2.5, 6.0, n), born=rng.random(n),
            ))

    def level(self, t):
        up = _smooth((t - self.start) / max(self.fade_in, 1e-6))
        down = 1.0 - _smooth((t - (self.end - self.fade_out)) / max(self.fade_out, 1e-6))
        return float(up * down)

    def sky_mask(self, frame):
        """1 where the picture is blue-dominant (night sky, buildings), 0 on the person; soft edge."""
        cv2, np = _libs()
        b, g, r = cv2.split(cv2.GaussianBlur(frame, (0, 0), 2.0).astype(np.float32))
        lo, hi = self.sky
        return _smooth(((b - 0.5 * (r + g)) - lo) / max(hi - lo, 1e-6))

    def apply(self, frame, k):
        cv2, np = _libs()
        t = k / self.fps
        lvl = self.level(t) * self.strength
        if lvl <= 0.002:
            return frame
        tt = t - self.start
        f = frame.astype(np.float32)
        sky = None
        for fl in self.flakes:
            show = np.clip((lvl - 0.85 * fl["born"]) / 0.15, 0, 1) * fl["alpha"]
            idx = np.nonzero(show > 0.01)[0]
            if idx.size == 0:
                continue
            span = self.h + 2 * fl["pad"]
            y = (fl["y0"] + fl["vy"] * tt) % span - fl["pad"]
            x = fl["x0"] + fl["wind"] * tt + fl["sway"] * np.sin(fl["w"] * tt + fl["ph"])
            vx = fl["wind"] + fl["sway"] * fl["w"] * np.cos(fl["w"] * tt + fl["ph"])
            layer = np.zeros((self.h, self.w), np.uint8)
            for i in idx:
                level = int(round(255 * show[i]))
                if fl["thick"]:
                    dx, dy = vx[i] / self.fps * fl["streak"], fl["vy"][i] / self.fps * fl["streak"]
                    p0 = (int(round((x[i] - dx) * 8)), int(round((y[i] - dy) * 8)))
                    p1 = (int(round(x[i] * 8)), int(round(y[i] * 8)))
                    cv2.line(layer, p0, p1, level, fl["thick"], cv2.LINE_AA, 3)
                else:
                    cv2.circle(layer, (int(round(x[i] * 8)), int(round(y[i] * 8))), int(round(fl["size"][i] * 8)),
                               level, -1, cv2.LINE_AA, 3)
            a = cv2.GaussianBlur(layer, (0, 0), fl["sigma"]).astype(np.float32) / 255.0
            if fl["behind"]:
                if sky is None:
                    sky = self.sky_mask(frame)
                a = a * sky
            f = f + (255.0 - f) * a[..., None]
        return np.clip(f, 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- the whole video

def _color_flags(src) -> list:
    """ffmpeg output flags that copy the source's colour tags (matrix, primaries, transfer, range)."""
    import subprocess

    names = (("color_space", "-colorspace"), ("color_primaries", "-color_primaries"),
             ("color_transfer", "-color_trc"), ("color_range", "-color_range"))
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=" + ",".join(n for n, _ in names), "-of", "default=noprint_wrappers=1", str(src)],
            capture_output=True, text=True, check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    tags = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
    flags = []
    for key, flag in names:
        value = tags.get(key, "unknown")
        if value and value != "unknown":
            flags += [flag, value]
    return flags


def retouch_video(src, dst, config: dict, *, ffmpeg: str = "ffmpeg", crf: int = 10, say=print) -> dict:
    """Write dst: src with every tooth zone repaired, an optional snow layer, and an optional span cut out
    (picture and sound, with a short crossfade).  config keys: zones [..], cut {from, to, fade}, snow {..}.
    Frame numbers always refer to src.  Returns a small report."""
    import subprocess
    import tempfile
    from . import media

    cv2, np = _libs()
    cap = cv2.VideoCapture(str(src))
    if not cap.isOpened():
        raise RuntimeError(f"cannot open {src}")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 24.0)
    w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    zones = [check_zone(z) for z in config.get("zones", [])]
    cut = config.get("cut")
    a, b = (int(cut["from"]), int(cut["to"])) if cut else (-1, -1)
    if cut and not 0 < a < b:
        raise ValueError("retouch cut: need 0 < from < to")
    fade = float(cut.get("fade", 0.12)) if cut else 0.0
    snow = None
    if config.get("snow"):
        snow = Snow(w, h, fps, **config["snow"])
    has_audio = bool(media.probe(Path(src))["has_audio"])

    repaired: dict = {}
    if zones:
        last = max(z["k1"] for z in zones)
        wanted = [dict() for _ in zones]
        k = 0
        while k <= last:
            ok, frame = cap.read()
            if not ok:
                break
            for zi, z in enumerate(zones):
                if z["k0"] <= k <= z["k1"]:
                    wanted[zi][k] = frame
            k += 1
        for zi, z in enumerate(zones):
            say(f"  repairing teeth, zone {zi + 1} (frames {z['k0']}-{z['k1']})...")
            repaired.update(repair_zone(wanted[zi], z))
        del wanted
        cap.release()
        cap = cv2.VideoCapture(str(src))

    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
           "-r", f"{fps:g}", "-i", "-", "-i", str(src)]
    if cut and has_audio:
        ta, tb = a / fps, b / fps
        graph = (f"[1:a]atrim=0:{ta + fade / 2:.4f},asetpts=PTS-STARTPTS[a0];"
                 f"[1:a]atrim=start={max(tb - fade / 2, 0):.4f},asetpts=PTS-STARTPTS[a1];"
                 f"[a0][a1]acrossfade=d={fade:.4f}:c1=tri:c2=tri[a]")
        cmd += ["-filter_complex", graph, "-map", "0:v", "-map", "[a]"]
    else:
        cmd += ["-map", "0:v"] + (["-map", "1:a"] if has_audio else [])
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart"]
    cmd += _color_flags(src)         # the frames were read and written with the same matrix, so keep the source's tags
    if has_audio:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    log = tempfile.TemporaryFile()
    proc = subprocess.Popen(cmd + [str(dst)], stdin=subprocess.PIPE, stderr=log)
    frames_in = frames_out = 0
    try:
        k = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            frames_in += 1
            if not (cut and a <= k < b):
                g = repaired.get(k, frame)
                if snow is not None:
                    g = snow.apply(g, k)
                proc.stdin.write(np.ascontiguousarray(g).tobytes())
                frames_out += 1
            k += 1
            if k % 120 == 0:
                say(f"  {k} frames...")
    except BrokenPipeError:
        pass
    finally:
        try:
            proc.stdin.close()
        except OSError:
            pass
        code = proc.wait()
        cap.release()
    if code != 0:
        log.seek(0)
        raise RuntimeError("ffmpeg failed while writing the edit:\n" + log.read().decode("utf-8", "replace")[-1500:])
    log.close()
    return {"frames_in": frames_in, "frames_out": frames_out, "fps": fps, "cut": [a, b] if cut else None,
            "zones": len(zones), "snow": snow is not None, "width": w, "height": h}
