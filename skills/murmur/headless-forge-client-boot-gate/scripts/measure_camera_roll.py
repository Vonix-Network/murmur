#!/usr/bin/env python3
"""Calibrated camera-roll measurement from a Minecraft frame.

Camera roll is the only thing that tilts the horizon, so in a flat world under open sky the
sky->terrain boundary angle IS the camera roll. Frame-difference metrics are deliberately NOT
used here: they measure the subject's own animation, not the camera.

Usage:
    measure_camera_roll.py --calibrate frame.png      # verify the detector, print the offset
    measure_camera_roll.py frame1.png frame2.png      # measure

Requires Pillow only.
"""
import sys
import math
import random

from PIL import Image

random.seed(7)


def is_sky(p):
    r, g, b = p
    return b > 140 and b > r + 18 and b > g + 8


def transitions(path, margin=0.10):
    """Per-column sky->terrain row, ignoring the outer margins (UI chrome)."""
    im = Image.open(path).convert("RGB")
    W, H = im.size
    px = im.load()
    mx, my = int(W * margin), int(H * margin)
    pts = []
    for x in range(mx, W - mx):
        for y in range(my, H - my):
            if not is_sky(px[x, y]):
                # require a run so a cloud / leaf / subject silhouette cannot trigger it
                if all(not is_sky(px[x, min(y + k, H - 1)]) for k in range(1, 5)):
                    pts.append((x, y))
                    break
    return pts, W, H


def ransac_angle(pts, tol=3.0, iters=400, min_inliers=60):
    if len(pts) < min_inliers:
        return None, 0, len(pts)
    best = (0, None)
    for _ in range(iters):
        (x1, y1), (x2, y2) = random.sample(pts, 2)
        if x2 == x1:
            continue
        m = (y2 - y1) / (x2 - x1)
        if abs(m) > 1.2:            # steeper than ~50deg is scenery, not a horizon
            continue
        b = y1 - m * x1
        inl = [(x, y) for x, y in pts if abs(y - (m * x + b)) <= tol]
        if len(inl) > best[0]:
            best = (len(inl), inl)
    if not best[1]:
        return None, 0, len(pts)
    inl = best[1]
    n = len(inl)
    sx = sum(p[0] for p in inl)
    sy = sum(p[1] for p in inl)
    sxx = sum(p[0] ** 2 for p in inl)
    sxy = sum(p[0] * p[1] for p in inl)
    den = n * sxx - sx * sx
    m = ((n * sxy - sx * sy) / den) if den else 0.0
    resid = sorted(abs(y - (m * x + ((sy - m * sx) / n))) for x, y in inl)
    return math.degrees(math.atan(m)), n, len(pts), resid[n // 2]


def measure(path):
    pts, W, H = transitions(path)
    return ransac_angle(pts) + (W, H)


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2

    if sys.argv[1] == "--calibrate":
        src = sys.argv[2]
        im = Image.open(src).convert("RGB")
        print(f"calibrating against {src} {im.size}")
        recovered = []
        for deg in (-20, -10, -5, 0, 5, 10, 20):
            tmp = f"/tmp/_cal_{deg}.png"
            im.rotate(deg, resample=Image.BILINEAR).save(tmp)
            a, ni, na, med = ransac_angle(transitions(tmp)[0])
            if a is None:
                print(f"  true={deg:+4d}  UNMEASURED (inliers {ni}/{na})")
                continue
            recovered.append(a - deg)
            print(f"  true={deg:+4d}  measured={a:+7.2f}  err={a - deg:+6.2f}  "
                  f"inliers={ni}/{na}  resid={med:.1f}px")
        if recovered:
            off = sum(recovered) / len(recovered)
            print(f"\nconstant offset = {off:+.2f}  ->  true_roll = measured - ({off:+.2f})")
            print("A detector whose errors drift with angle is broken; an offset that stays "
                  "constant is fine and must be subtracted before reporting.")
        return 0

    for path in sys.argv[1:]:
        a, ni, na, med, W, H = measure(path)
        if a is None:
            print(f"{path}: UNMEASURED (inliers {ni}/{na}) — detector failed, do not report a value")
        else:
            print(f"{path}: measured={a:+7.2f}deg  inliers={ni}/{na}  resid={med:.1f}px  {W}x{H}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
