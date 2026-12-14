"""Ground-truth check for cadence.py: synthetic clips with a known hold rate,
encoded lossy so compression noise is present like in real footage."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import cadence  # noqa: E402

FPS = 24
N = 72


def make(path, step, pan=False):
    w, h = 384, 216
    rng = np.random.default_rng(0)
    bg = (rng.random((h, w * 2)) * 60 + 80).astype(np.uint8)
    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray",
         "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
         "-crf", "28", "-pix_fmt", "yuv420p", path],
        stdin=subprocess.PIPE,
    )
    for i in range(N):
        if pan and pan < 0:  # camera itself stepped on twos, 1 px per step
            off = (i // 2) * int(-pan)
        else:
            off = int(i * pan) if pan else 0
        f = bg[:, off: off + w].copy()
        k = (i // step) * step  # character pose index, held for `step` frames
        x = 40 + k * 4
        f[80:140, x: x + 40] = 250
        p.stdin.write(f.tobytes())
    p.stdin.close()
    p.wait()


def run(step, pan):
    with tempfile.TemporaryDirectory() as d:
        v = os.path.join(d, "c.mp4")
        make(v, step, pan)
        r = cadence.analyze(cadence.frames(v, 0, N / FPS, FPS))
    return r


def main():
    # (figure step, camera pans on ones?, figure verdict, camera verdict)
    cases = [(1, False, "ones", "still"), (2, False, "twos", "still"),
             (3, False, "threes", "still"), (2, 3, "twos", "ones"),
             (3, 3, "threes", "ones"),
             # slow pan: about 0.6 px per frame at decode size, the case
             # integer alignment gets wrong
             (2, 1.3, "twos", "ones"), (1, 1.3, "ones", "ones"),
             # whole frame stepped: camera moves 0.5 px (decoded) every 2nd frame
             (2, -1, "twos", "twos")]
    ok = True
    for step, pan, want, want_cam in cases:
        r = run(step, pan)
        line = f"step={step} pan={pan} -> figure {r['verdict']}, camera {r['camera']}, share={r.get('hold_share')}"
        if r["verdict"] != want or r["camera"] != want_cam:
            ok = False
            line += f"  FAIL (want figure {want}, camera {want_cam})"
        print(line)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
