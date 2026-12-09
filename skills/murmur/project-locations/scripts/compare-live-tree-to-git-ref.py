#!/usr/bin/env python3
"""Compare a live (usually non-git) tree against a git ref, using git blob hashes.

Answers "is the live source the same as / newer than this ref?" with counts and
path lists, without needing git or a checkout inside the live tree.

Generate the lstree on a host that HAS the repo (clone, bare --filter=blob:none
clone, or an extracted bundle):

    git ls-tree -r <ref> > /tmp/lstree.txt      # lines: '<mode> blob <sha>\t<path>'
    scp /tmp/lstree.txt <livetarget>:/var/tmp/lstree.txt

Then on the live host:

    python3 compare-live-tree-to-git-ref.py --root /var/www/App --lstree /var/tmp/lstree.txt

Always exits 0: it is a report tool, not a gate. Read the printed counts.
If `differing` and `live-only` are non-zero, the live tree is ahead of the ref.
"""
import argparse
import hashlib
import os
import sys

# Runtime-only paths that must never be counted as divergence.
DEFAULT_EXCLUDES = (
    "node_modules/",
    "public/uploads/",
    "data/",
    "admin-mui/dist/",
    ".npm/",
    ".git/",
    "dist/",
)


def blob_sha(path):
    with open(path, "rb") as fh:
        body = fh.read()
    return hashlib.sha1(b"blob %d\0" % len(body) + body).hexdigest()


def excluded(rel, excludes):
    return any(rel == e.rstrip("/") or rel.startswith(e) or (e in rel) for e in excludes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="live tree root, e.g. /var/www/App")
    ap.add_argument("--lstree", required=True, help="output of: git ls-tree -r <ref>")
    ap.add_argument("--exclude", action="append", default=[],
                    help="extra excluded path fragment (repeatable)")
    ap.add_argument("--show", type=int, default=30, help="paths to list per bucket")
    args = ap.parse_args()

    excludes = list(DEFAULT_EXCLUDES) + args.exclude
    same = []
    differ = []
    missing = []
    listed = set()

    with open(args.lstree) as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or "\t" not in line:
                continue
            meta, rel = line.split("\t", 1)
            fields = meta.split()
            if len(fields) < 3 or fields[1] != "blob":
                continue  # submodule / tree / symlink entry
            sha = fields[2]
            listed.add(rel)
            full = os.path.join(args.root, rel)
            if not os.path.isfile(full):
                missing.append(rel)
                continue
            (same if blob_sha(full) == sha else differ).append(rel)

    live_only = []
    for dirpath, dirnames, filenames in os.walk(args.root):
        dirnames[:] = [d for d in dirnames if d != ".git"]
        for name in filenames:
            rel = os.path.relpath(os.path.join(dirpath, name), args.root)
            if excluded(rel, excludes) or rel in listed:
                continue
            live_only.append(rel)

    print("ref blobs listed      :", len(listed))
    print("identical to ref      :", len(same))
    print("differing (live edit):", len(differ))
    print("in ref, missing live  :", len(missing))
    print("live-only (not in ref):", len(live_only))
    for label, bucket in (("differing", differ), ("missing live", missing), ("live-only", live_only)):
        if bucket:
            print("\n-- %s (first %d) --" % (label, args.show))
            for rel in sorted(bucket)[: args.show]:
                print("  ", rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
