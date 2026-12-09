#!/usr/bin/env python3
"""Patch invalid ResourceLocation strings baked into gzipped structure NBTs
inside an extracted modpack/mod jar tree.

Fixes the worldgen-crash class documented in
references/modpack-nbt-resourcelocation-crash-fix.md (e.g. a structure's chest
block-entity LootTable tag pointing at an uppercase/illegal id that vanilla
ResourceLocation rejects, crashing feature placement during chunk gen).

Requires: nbtlib  (python3 -m venv venv && . venv/bin/activate && pip install nbtlib)

Usage:
    python3 patch_modpack_nbt_resloc.py <extracted_dir>
Edit the FIX dict below to match the bad refs you enumerated with:
    for f in $(find <dir> -name '*.nbt'); do
      zcat "$f" 2>/dev/null | strings | grep -oE '<ns>:[a-z0-9_/]*[A-Z][A-Za-z0-9_/]*'
    done | sort | uniq -c

Each key is the exact bad string; each value the correct lowercase id whose
loot-table file you have confirmed EXISTS in the jar. Do not invent targets.
"""
import sys, os, glob
try:
    import nbtlib
    from nbtlib import String
except ImportError:
    sys.exit("nbtlib not installed: python3 -m venv venv && . venv/bin/activate && pip install nbtlib")

# ---- EDIT THIS MAP for the pack you're patching -------------------------
FIX = {
    "epic:chests/DungeonPoop1":  "epic:chests/dungeon_poop1",
    "epic:chests/DungeonPoop2":  "epic:chests/dungeon_poop2",
    "epic:chests/DungeonRandom": "epic:chests/dungeon_random",
    "epic:chests/DungeonSand":   "epic:chests/dungeon_sand",
    "epic:chests/DungeonZombie": "epic:chests/dungeon_zombie",
}
# -------------------------------------------------------------------------

def walk(tag):
    """Recursively fix String tags in Compound/List; return count of fixes."""
    n = 0
    if isinstance(tag, nbtlib.Compound):
        for k in list(tag.keys()):
            v = tag[k]
            if isinstance(v, String) and str(v) in FIX:
                tag[k] = String(FIX[str(v)]); n += 1
            else:
                n += walk(v)
    elif isinstance(tag, nbtlib.List):
        for i in range(len(tag)):
            v = tag[i]
            if isinstance(v, String) and str(v) in FIX:
                tag[i] = String(FIX[str(v)]); n += 1
            else:
                n += walk(v)
    return n

def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    root = sys.argv[1]
    total_files = total_fixes = 0
    patched = []
    for f in glob.glob(os.path.join(root, '**', '*.nbt'), recursive=True):
        try:
            nf = nbtlib.load(f)          # auto-detects gzip
        except Exception as e:
            print("SKIP(load-err)", f, e); continue
        c = walk(nf.root if hasattr(nf, 'root') else nf)
        if c:
            nf.save(f)                   # preserves gzip + byte order
            patched.append((f, c)); total_fixes += c
        total_files += 1
    print(f"scanned {total_files} nbt files, fixed {total_fixes} refs in {len(patched)} files")
    for p, c in patched:
        print(f"  {c:3d}  {p}")
    if total_fixes == 0:
        print("NOTE: 0 fixes. Confirm the FIX map keys match the exact bad strings "
              "(re-run the enumerate command in the module docstring).")

if __name__ == "__main__":
    main()
