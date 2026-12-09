#!/usr/bin/env python3
"""Reproduce a pinned tree digest so a peer's 'verified' claim can be checked.

Digest definition (must match the claimant's, or the comparison is meaningless):

    sha256 over, for each file sorted by relpath:
        relpath \0 sha256hex \0 size \n

Usage:
    python tree-digest.py <dir> [--ext SKILL.md]
    python tree-digest.py <dirA> <dirB>          # compare two trees file by file

Prints the digest plus file count and byte total. When two trees are given, prints
IDENTICAL or the differing / missing / local-only file names, which localises a
mismatch instead of just reporting one.
"""

from __future__ import annotations

import hashlib
import os
import sys


def walk(root: str, only_name: str | None = None) -> dict[str, tuple[str, int]]:
    out: dict[str, tuple[str, int]] = {}
    for dirpath, _dirs, files in os.walk(root):
        for name in files:
            if only_name and name != only_name:
                continue
            path = os.path.join(dirpath, name)
            try:
                with open(path, "rb") as fh:
                    data = fh.read()
            except OSError:
                continue
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            out[rel] = (hashlib.sha256(data).hexdigest(), len(data))
    return out


def digest(entries: dict[str, tuple[str, int]]) -> str:
    h = hashlib.sha256()
    for rel in sorted(entries):
        dg, size = entries[rel]
        h.update(rel.encode())
        h.update(b"\0")
        h.update(dg.encode())
        h.update(b"\0")
        h.update(str(size).encode())
        h.update(b"\n")
    return h.hexdigest()


def main(argv: list[str]) -> int:
    args = [a for a in argv[1:] if not a.startswith("--")]
    only = None
    for a in argv[1:]:
        if a.startswith("--ext"):
            only = a.split("=", 1)[1] if "=" in a else None
    if only is None and "--ext" in argv[1:]:
        only = argv[argv.index("--ext") + 1]
    if not args:
        print(__doc__)
        return 2

    a = walk(args[0], only)
    print(f"{args[0]}\n  files={len(a)}  bytes={sum(s for _, s in a.values())}\n  digest={digest(a)}")
    if len(args) > 1:
        b = walk(args[1], only)
        print(f"{args[1]}\n  files={len(b)}  bytes={sum(s for _, s in b.values())}\n  digest={digest(b)}")
        differing = [k for k in a if k in b and a[k][0] != b[k][0]]
        missing = [k for k in a if k not in b]
        only_local = [k for k in b if k not in a]
        verdict = "IDENTICAL" if not (differing or missing or only_local) else "DIVERGENT"
        print(f"  {verdict}  differing={len(differing)} missing={len(missing)} local-only={len(only_local)}")
        for label, items in (("differing", differing), ("missing", missing), ("local-only", only_local)):
            if items:
                print(f"    {label}: {items[:10]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
