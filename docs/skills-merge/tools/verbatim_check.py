#!/usr/bin/env python3
"""Verbatim coverage: % of output skill lines carried verbatim from named sources.

Line-normalised containment: each non-empty output line (outside the provenance
comment and frontmatter) is checked for exact normalised presence in the union
of named source SKILL.md lines. Unmatched lines are the seams. Emits a coverage
report row + detail.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

FM_RE = re.compile(r"^---\s*\n.*?\n---\s*\n", re.DOTALL)
PROV_RE = re.compile(r"^<!-- provenance:.*?-->$")


def norm(line: str) -> str:
    return re.sub(r"\s+", " ", line.strip())


def body_lines(path: Path):
    text = path.read_text()
    text = FM_RE.sub("", text, count=1)
    out = []
    for ln in text.splitlines():
        s = ln.strip()
        if not s or PROV_RE.match(s):
            continue
        out.append(norm(ln))
    return out


def coverage(out_path: Path, source_paths):
    src_lines = set()
    for p in source_paths:
        src_lines.update(body_lines(p))
    out = body_lines(out_path)
    if not out:
        return {"verbatim_pct": 0.0, "total": 0, "matched": 0, "seam_lines": []}
    matched = sum(1 for ln in out if ln in src_lines)
    seams = [ln for ln in out if ln not in src_lines]
    return {
        "verbatim_pct": round(100.0 * matched / len(out), 1),
        "total": len(out),
        "matched": matched,
        "seam_lines": seams[:40],
        "seam_count": len(seams),
    }


if __name__ == "__main__":
    out_path = Path(sys.argv[1])
    sources = [Path(s) for s in sys.argv[2:]]
    r = coverage(out_path, sources)
    r["output"] = str(out_path)
    r["sources"] = [str(s) for s in sources]
    print(json.dumps(r, indent=2))
