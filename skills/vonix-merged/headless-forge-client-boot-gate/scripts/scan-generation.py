#!/usr/bin/env python3
"""Prove a structure/feature actually GENERATED, by scanning chunk palettes.

/locate proves the placement logic is registered. /place proves a template is well-formed.
Neither proves the thing was written into natural terrain. This reads the region files that
exist on disk and looks for the mod's block ids in each chunk's palette block.

Why this and not a world probe: `forceload` may or may not make a position queryable, and its
effect is version/timing dependent — a one-position probe returns `That position is not
loaded`, which is indistinguishable from a tag miss. A region scan sees what was actually
written, for every chunk, regardless.

Discipline this script assumes the operator kept:
  * a FRESH world (fixed seed, delete world/ before the run)
  * NO /place, /fill or /setblock anywhere near the scanned region — a command-touched world
    voids the evidence (block placement and natural generation are indistinguishable after)
  * forceload only, which marks chunks without placing blocks

Usage:
  ./scan-generation.py --region <world>/region --block mymod:my_stone --block mymod:my_ore

Exit: 0 found, 1 not found, 2 nothing to scan.
"""
import argparse
import gzip
import os
import struct
import sys
import zlib


def read_region(path):
    """Yield (global_chunk_x, global_chunk_z, nbt_bytes) for each present chunk."""
    rx, rz = [int(p) for p in os.path.basename(path).split(".")[1:3]]
    with open(path, "rb") as f:
        header = f.read(8192)
        if len(header) < 8192:
            return
        locations = struct.unpack(">1024I", header[:4096])
        for idx, loc in enumerate(locations):
            if loc == 0:
                continue
            f.seek((loc >> 8) * 4096)
            ln = struct.unpack(">I", f.read(4))[0]
            if ln <= 1:
                continue
            comp = f.read(1)[0]
            payload = f.read(ln - 1)
            try:
                if comp == 1:
                    nbt = gzip.decompress(payload)
                elif comp == 2:
                    nbt = zlib.decompress(payload)
                elif comp == 3:
                    nbt = payload
                else:
                    continue
            except Exception:
                continue
            local_x, local_z = idx % 32, idx // 32
            yield rx * 32 + local_x, rz * 32 + local_z, nbt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--region", default="world/region")
    ap.add_argument("--block", action="append", required=True,
                    help="block id to look for; repeatable")
    ap.add_argument("--sample", type=int, default=4, help="chunks to detail per region file")
    a = ap.parse_args()

    if not os.path.isdir(a.region):
        print(f"  no region dir at {a.region}")
        return 2
    files = sorted(f for f in os.listdir(a.region) if f.endswith(".mca"))
    if not files:
        print("  no .mca files — world not generated")
        return 2

    names = {b.split(":")[1]: b for b in a.block}
    scanned = 0
    hits, per_file, coords = {}, {}, []
    for rf in files:
        for cx, cz, nbt in read_region(os.path.join(a.region, rf)):
            scanned += 1
            found = [n for n in names if n.encode() in nbt]
            if not found:
                continue
            per_file.setdefault(rf, []).append((cx, cz, found))
            coords.append((cx, cz))
            for n in found:
                hits[n] = hits.get(n, 0) + 1

    print(f"  region files   : {len(files)}")
    print(f"  chunks scanned : {scanned}")
    print(f"  chunks with hits: {sum(len(v) for v in per_file.values())}")
    for rf, lst in per_file.items():
        print(f"    {rf}: {len(lst)} chunk(s)")
        for cx, cz, found in lst[:a.sample]:
            print(f"      chunk[{cx},{cz}] {sorted(set(found))}")

    if not hits:
        print("\nRESULT: FAIL — none of the blocks appear in any generated chunk")
        return 1

    print("\n  palette present:")
    for k, v in sorted(hits.items(), key=lambda x: -x[1]):
        print(f"    {k:34s} in {v} chunk(s)")
    if coords:
        xs = [c[0] for c in coords]
        zs = [c[1] for c in coords]
        print(f"\n  hit extent: chunk x[{min(xs)}..{max(xs)}] z[{min(zs)}..{max(zs)}]")
        print("  Correlate these against /locate's reported position — an offset within the")
        print("  structure's own size is what distinguishes a structure from scattered blocks.")
    print("\nRESULT: PASS — written into generated terrain")
    return 0


if __name__ == "__main__":
    sys.exit(main())
