"""Zoomed crops: crops.py VIDEO OUT.jpg COLSxROWS W H ZOOM t:cx:cy ..."""
import pathlib, subprocess, sys, tempfile
video, out, grid = sys.argv[1], sys.argv[2], sys.argv[3]
w, h, zoom = int(sys.argv[4]), int(sys.argv[5]), float(sys.argv[6])
cols, rows = (int(n) for n in grid.split("x"))
font = "C\\:/Windows/Fonts/arialbd.ttf"
with tempfile.TemporaryDirectory() as tmp:
    for n, spec in enumerate(sys.argv[7:]):
        t, cx, cy = (float(v) for v in spec.split(":"))
        x, y = max(int(cx - w / 2), 0), max(int(cy - h / 2), 0)
        vf = (f"crop={w}:{h}:{x}:{y},scale={int(w * zoom)}:{int(h * zoom)}:flags=lanczos,"
              f"drawtext=fontfile='{font}':text='{t:.2f}s':x=8:y=8:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=5")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                        "-vf", vf, str(pathlib.Path(tmp) / f"f{n:02d}.png")], check=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "1", "-i", str(pathlib.Path(tmp) / "f%02d.png"),
                    "-vf", f"tile={cols}x{rows}:padding=6:color=black", "-frames:v", "1", "-q:v", "2", out], check=True)
print(out)
