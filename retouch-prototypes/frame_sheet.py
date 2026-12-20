"""Contact sheet of frames at chosen times: frame_sheet.py VIDEO OUT.jpg COLSxROWS WIDTH t1 t2 ..."""
import pathlib, subprocess, sys, tempfile

video, out, grid, width = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
times = [float(t) for t in sys.argv[5:]]
cols, rows = (int(n) for n in grid.split("x"))
font = "C\\:/Windows/Fonts/arialbd.ttf"
with tempfile.TemporaryDirectory() as tmp:
    for n, t in enumerate(times):
        label = f"{t:.2f}s"
        vf = (f"scale={width}:-2,drawtext=fontfile='{font}':text='{label}':x=10:y=10:fontsize={max(width // 14, 18)}:"
              "fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=6")
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{t:.3f}", "-i", video, "-frames:v", "1",
                        "-vf", vf, str(pathlib.Path(tmp) / f"f{n:02d}.png")], check=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "1", "-i", str(pathlib.Path(tmp) / "f%02d.png"),
                    "-vf", f"tile={cols}x{rows}:padding=6:color=black", "-frames:v", "1", "-q:v", "3", out], check=True)
print(out)
