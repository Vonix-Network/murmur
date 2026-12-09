#!/usr/bin/env python3
"""Render an entry WITH a 2-block (32-unit) player silhouette beside it, so "does it dwarf the player" is visible
instead of argued.

    python scripts/render_with_scale.py <entry_dir> [--out preview_scaled]

How it works: writes a temporary .geo.json containing the entry's bones plus a synthetic `scale_reference_player`
bone (32 units tall, humanoid, grey so it never competes with the creature's colour hierarchy), points the project's
own renderer (tools/render_model.py + tools/pngio.py) at that copy, and lets its auto-framing place both at true
relative scale. The entry itself is never modified.

Two traps this file already handles:
  * render_model.load_geo has its path bound at definition time, so assigning render_model.GEO afterwards is ignored —
    the loader is rebound here;
  * render_model.main() parses sys.argv, which would reject this script's own arguments — argv is cleared first.

Prints the creature height in players (units / 32); quote that number in reports.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import render_model as R  # noqa: E402  — expects tools/render_model.py + tools/pngio.py next to this script


def find_geo(entry: str) -> str:
    direct = os.path.join(entry, "src", "main", "resources", "assets", "vonix_berk_bosses", "geo",
                          "ashcrown_wyrm.geo.json")
    if os.path.exists(direct):
        return direct
    for root, _dirs, files in os.walk(entry):
        for f in files:
            if f.endswith(".geo.json"):
                return os.path.join(root, f)
    raise SystemExit(f"no .geo.json under {entry}")


def find_texture(entry: str) -> str:
    for root, _dirs, files in os.walk(entry):
        for f in files:
            if f == "ashcrown_wyrm.png":
                return os.path.join(root, f)
    raise SystemExit(f"no ashcrown_wyrm.png under {entry}")


def model_extents(geo_path: str):
    data = json.load(open(geo_path, encoding="utf8"))
    geom = data["minecraft:geometry"][0]
    xs, ys = [], []
    for b in geom["bones"]:
        for c in b.get("cubes", []):
            xs += [c["origin"][0], c["origin"][0] + c["size"][0]]
            ys += [c["origin"][1], c["origin"][1] + c["size"][1]]
    return min(xs), max(xs), min(ys), max(ys)


def player_bone(x: float, y0: float) -> dict:
    """A 32-unit humanoid: legs, torso, one arm forward, head. Blocky on purpose."""
    return {
        "name": "scale_reference_player",
        "pivot": [x, y0, 0],
        "cubes": [
            {"origin": [x - 2, y0, -2], "size": [4, 14, 4], "uv": [0, 0]},
            {"origin": [x - 3, y0 + 14, -3], "size": [6, 12, 6], "uv": [0, 0]},
            {"origin": [x - 2, y0 + 10, -6], "size": [4, 3, 3], "uv": [0, 0]},
            {"origin": [x - 2, y0 + 26, -2], "size": [5, 6, 5], "uv": [0, 0]},
        ],
    }


def _load_geo(path):
    with open(path, encoding="utf-8") as handle:
        data = json.load(handle)
    geometry = data["minecraft:geometry"][0]
    return {bone["name"]: bone for bone in geometry["bones"]}, geometry["description"]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("entry")
    ap.add_argument("--out", default="preview_scaled")
    args = ap.parse_args()

    entry = os.path.abspath(args.entry)
    geo_path = find_geo(entry)
    tex_path = find_texture(entry)
    _min_x, max_x, min_y, max_y = model_extents(geo_path)

    data = json.load(open(geo_path, encoding="utf8"))
    geom = data["minecraft:geometry"][0]
    px = max_x + 14                      # clear of the wingtip, on the ground plane
    geom["bones"].append(player_bone(px, 0))

    tmpdir = tempfile.mkdtemp(prefix="scalegeo_")
    tmp_geo = os.path.join(tmpdir, "scaled.geo.json")
    json.dump(data, open(tmp_geo, "w", encoding="utf8"), indent=1)

    out_dir = os.path.join(entry, args.out)
    os.makedirs(out_dir, exist_ok=True)

    R.GEO = tmp_geo
    R.TEXTURE = tex_path
    R.PREVIEW_DIR = out_dir
    R.load_geo = lambda path=None: _load_geo(tmp_geo)
    sys.argv = [sys.argv[0]]
    R.main()
    shutil.rmtree(tmpdir, ignore_errors=True)

    height = max_y - min_y
    print(f"player silhouette at x={px:.0f}, 32 units tall; creature height {height:.0f} units "
          f"= {height / 32:.2f} players tall")


if __name__ == "__main__":
    main()
