#!/usr/bin/env python3
"""Render-sanity probe for a dark-palette Minecraft entity candidate.

Answers three questions that normally cost a full review round:
  1. ATLAS: does every face's UV rect in the atlas contain opaque pixels
     (0 dropped faces)? A dropped face silently renders as background.
  2. HOLES: pixels the textured pass shows as backdrop while the flat-shaded
     pass shows ink. The flat pass ignores texture value, so any delta is a
     dropped/transparent surface, not a dark-on-dark illusion.
  3. VALUE COLLISION: materials whose base colour sits within COLLISION_LIMIT
     of the render backdrop. Those faces are invisible in preview renders even
     though every gate passes — render on a lighter backdrop or raise the floor.

Usage:
    python scripts/render_sanity_probe.py <builder_module.py> [bosslib.py] \
        [--backdrop 92,96,104] [--views front:180,side:90]

<builder_module.py> must (a) import bosslib as B and set B.paint_face, and
(b) expose build() -> list-of-bones (dicts with 'name','pivot','cubes') and
MATERIALS: {name: {'base': (r,g,b), 'dark': ..., 'light': ...}}. Both builders
in this workflow's tool trees already match that contract.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
import sys


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, os.path.abspath(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("builder", help="builder python module (exposes build(), MATERIALS, bosslib as B)")
    ap.add_argument("bosslib", nargs="?", help="path to bosslib.py if the builder did not import it")
    ap.add_argument("--backdrop", default="92,96,104", help="preview background RGB")
    ap.add_argument("--views", default="front:180,side:90", help="name:yaw[,name:yaw...] (pitch fixed at 8)")
    ap.add_argument("--limit", type=int, default=12, help="RGB distance below which a material collides with the backdrop")
    args = ap.parse_args()

    builder = load_module(args.builder, "candidate_builder")
    if builder.B is None and args.bosslib:
        builder.B = load_module(args.bosslib, "bosslib_probe")
    B = builder.B
    backdrop = tuple(int(v) for v in args.backdrop.split(","))

    model = {"identifier": "probe", "bones": builder.build()}
    cubes = [c for b in model["bones"] for c in b.get("cubes", [])]
    lo = [min(min(c["origin"][i] for c in cubes),
              min(c["origin"][i] + c["size"][i] for c in cubes)) for i in range(3)]
    hi = [max(max(c["origin"][i] for c in cubes),
              max(c["origin"][i] + c["size"][i] for c in cubes)) for i in range(3)]
    model["_center"] = [(lo[i] + hi[i]) / 2 for i in range(3)]

    atlas, size = B.build_atlas(cubes)

    # --- 1. atlas alpha audit inside every face's UV rect
    px = atlas.load()
    dropped = 0
    for c in cubes:
        for face, (ux, vy) in c.get("uv", {}).items():
            fw, fh = B.face_size(face, c["size"])
            t = sum(1 for y in range(vy, vy + fh)
                    for x in range(ux, ux + fw) if px[x, y][3] == 0)
            if t:
                dropped += 1
                print(f"FAIL ATLAS {c['name']}/{face}: {t} transparent px inside uv rect")
    print(f"{'PASS' if dropped == 0 else 'FAIL'} atlas: {dropped} faces with transparent uv area")

    # --- 2. flat-vs-textured hole probe + ink coverage per view
    for name, yaw in [(v.split(":")[0], float(v.split(":")[1])) for v in args.views.split(",")]:
        ppu = B.fit_camera(model, yaw, 8, (700, 700), fill=0.88)
        flat = B.render(model, atlas, size, yaw, 8, ppu, (700, 700), flat_shade=1.0).convert("RGB")
        tex = B.render(model, atlas, size, yaw, 8, ppu, (700, 700), bg=(*backdrop, 255)).convert("RGB")
        fp, tp = flat.load(), tex.load()
        is_bg = lambda p: max(abs(p[i] - backdrop[i]) for i in range(3)) < 25
        holes = sum(1 for y in range(700) for x in range(700) if is_bg(tp[x, y]) and not is_bg(fp[x, y]))
        print(f"{'PASS' if holes < 700 * 0.01 else 'FAIL'} holes[{name}]: {holes} px"
              f" textured-as-backdrop / flat-as-ink")

    # --- 3. value collision: material base vs backdrop
    collisions = []
    for name, m in builder.MATERIALS.items():
        d = max(abs(m["base"][i] - backdrop[i]) for i in range(3))
        if d < args.limit:
            collisions.append(name)
            print(f"FAIL COLLISION {name}: base {m['base']} within {args.limit} of backdrop {backdrop}")
    print(f"{'PASS' if not collisions else 'FAIL'} collision:"
          f" {len(collisions)} materials near-backdrop ({', '.join(collisions) or 'none'})")

    # darkest/lightest material values for quick contrast read
    lum = lambda c: 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    vals = sorted((round(lum(m["base"])), n) for n, m in builder.MATERIALS.items())
    print("value ladder (base luminance): " + ", ".join(f"{n}={l}" for l, n in vals))


if __name__ == "__main__":
    main()
