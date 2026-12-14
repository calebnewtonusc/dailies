"""Measure animation cadence (on ones, twos, threes) per shot from a video.

A pose held for N frames shows up as N-1 near-zero frame differences in a
row. Measured per tile on a grid, so a camera moving on ones does not hide a
character held on twos: a tile only counts where something in it moves.

usage: cadence.py VIDEO SHOTS_JSON OUT_JSON [--shots 1,2,3]
SHOTS_JSON: {"fps": .., "shots": [{"n", "start", "end"}]} (spiderverse-replica format)
"""
import json
import subprocess
import sys

import numpy as np

W, H = 192, 108  # decode size
GX, GY = 8, 4  # tile grid


def frames(video, start, end, fps):
    cmd = [
        "ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", video,
        "-t", f"{end - start:.3f}", "-vf", f"scale={W}:{H},format=gray",
        "-f", "rawvideo", "-",
    ]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    n = len(raw) // (W * H)
    return np.frombuffer(raw[: n * W * H], np.uint8).reshape(n, H, W).astype(np.float32)


def shift_between(a, b):
    """Integer (dy, dx) that best aligns b onto a, by phase correlation."""
    fa, fb = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    r = fa * np.conj(fb)
    r /= np.abs(r) + 1e-6
    c = np.fft.ifft2(r).real
    py, px = np.unravel_index(np.argmax(c), c.shape)

    def refine(m1, c0, p1):  # parabola through the peak and its neighbours
        den = m1 - 2 * c0 + p1
        return 0.0 if abs(den) < 1e-9 else 0.5 * (m1 - p1) / den

    dy = py + refine(c[(py - 1) % H, px], c[py, px], c[(py + 1) % H, px])
    dx = px + refine(c[py, (px - 1) % W], c[py, px], c[py, (px + 1) % W])
    if dy > H / 2:
        dy -= H
    if dx > W / 2:
        dx -= W
    return float(dy), float(dx)


def fshift(img, dy, dx):
    """Shift by a fractional amount (Fourier shift theorem)."""
    ky = np.fft.fftfreq(img.shape[0])[:, None]
    kx = np.fft.fftfreq(img.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (ky * dy + kx * dx))).real


def tile_diffs(f):
    """Per-tile frame differences after cancelling the global camera shift,
    so a pan on ones doesn't mask a character held on twos."""
    m = 8  # border dropped after shifting
    d = []
    tile_diffs.shifts = []
    for i in range(1, len(f)):
        dy, dx = shift_between(f[i], f[i - 1])
        tile_diffs.shifts.append((dy, dx))
        prev = fshift(f[i - 1], dy, dx)
        diff = np.abs(f[i] - prev)
        diff[:m], diff[-m:], diff[:, :m], diff[:, -m:] = 0, 0, 0, 0
        d.append(diff)
    d = np.array(d)  # (n-1, H, W)
    th, tw = H // GY, W // GX
    d = d[:, : th * GY, : tw * GX].reshape(len(d), GY, th, GX, tw).mean(axis=(2, 4))
    return d.reshape(len(d), -1)  # (n-1, tiles)


def runs(moving):
    """Lengths of holds: each pose lasts 1 + number of still frames after it."""
    out, cur = [], 1
    for m in moving:
        if m:
            out.append(cur)
            cur = 1
        else:
            cur += 1
    out.append(cur)
    return out[1:-1]  # drop partial holds at shot edges


def analyze(f):
    if len(f) < 8:
        return None
    d = tile_diffs(f)
    # 0.3 px: shot 16 of the reference jitters 0.02 to 0.15 px on a locked
    # camera, which 0.15 read as a camera on twos.
    mag = np.array([np.hypot(*s) for s in tile_diffs.shifts])
    # A whole frame held still shows an exact zero shift; real steps between
    # holds can be small (0.14 px in reference shot 24), so first look for
    # the zero / nonzero alternation, then fall back to a 0.3 px threshold.
    held = mag < 0.03
    stepped = 0.3 < held.mean() < 0.75 and np.median(mag[~held]) > 0.1 if (~held).any() else False
    cam_moving = list(~held) if stepped else list(mag > 0.3)
    cam = "still"
    if np.mean(cam_moving) > 0.2:
        cr = runs(cam_moving)
        cam = {1: "ones", 2: "twos", 3: "threes"}.get(
            int(round(np.median(cr))) if cr else 1, "fours+")
    # Noise floor from compression: the quieter quarter of aligned tile diffs.
    floor = np.percentile(d, 25)
    thresh = max(0.8, floor * 3)
    tiles = []
    for t in range(d.shape[1]):
        col = d[:, t]
        if (col > thresh).sum() < 4:
            continue  # this tile barely moves; it tells us nothing
        # Alignment leaves a residual on every frame, so a fixed threshold
        # reads a held pose as moving. Split this tile's diffs in two
        # (1-D 2-means): if a low "held" cluster sits well under a high
        # "pose change" cluster, cut between them; otherwise every frame moves.
        lo, hi = np.percentile(col, 10), np.percentile(col, 90)
        for _ in range(20):
            cut = (lo + hi) / 2
            a, b = col[col <= cut], col[col > cut]
            if not len(a) or not len(b):
                break
            lo, hi = a.mean(), b.mean()
        bimodal = hi > 2.5 * lo + 0.5 and (col <= cut).sum() >= 3
        moving = col > max(thresh, cut) if bimodal else np.ones_like(col, bool)
        r = runs(moving)
        if len(r) < 3:
            continue
        tiles.append((hi, r))
    # Keep the tiles where the big motion is. Background tiles only carry
    # alignment residual, which jitters and would vote for a fake rate.
    if tiles:
        top = max(h for h, _ in tiles)
        tiles = [r for h, r in tiles if h >= 0.5 * top]
    if not tiles:
        return {"verdict": "static", "camera": cam, "active_tiles": 0}
    allr = np.concatenate([np.array(r) for r in tiles])
    hist = {k: float(np.mean(np.clip(allr, 1, 4) == k)) for k in (1, 2, 3, 4)}
    per_tile = [float(np.median(r)) for r in tiles]
    verdict = {1: "ones", 2: "twos", 3: "threes"}.get(int(round(np.median(allr))), "fours+")
    mixed = len(set(int(round(p)) for p in per_tile)) > 1
    return {
        "verdict": verdict,
        "camera": cam,
        "mixed_rates": mixed,
        "hold_share": {"1": hist[1], "2": hist[2], "3": hist[3], "4+": hist[4]},
        "tile_medians": sorted(per_tile),
        "active_tiles": len(tiles),
        "noise_thresh": float(thresh),
    }


def main():
    video, shots_path, out = sys.argv[1:4]
    pick = None
    if "--shots" in sys.argv:
        pick = {int(x) for x in sys.argv[sys.argv.index("--shots") + 1].split(",")}
    spec = json.load(open(shots_path))
    res = {}
    for s in spec["shots"]:
        if pick and s["n"] not in pick:
            continue
        r = analyze(frames(video, s["start"], s["end"], spec["fps"]))
        res[s["n"]] = r
        print(s["n"], r and r["verdict"], r and r.get("hold_share"), flush=True)
    json.dump(res, open(out, "w"), indent=1)


if __name__ == "__main__":
    main()
