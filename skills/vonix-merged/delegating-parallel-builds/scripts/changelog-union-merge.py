#!/usr/bin/env python3
"""In-place union-merge of CHANGELOG.md conflicts.

When N parallel subagents all add entries under `## [Unreleased]`, sequential
integration merges produce N-1 conflicts in that section. This script walks
all `<<<<<<< / ======= / >>>>>>>` blocks in CHANGELOG.md, splits each side by
`### <section>` header, concatenates same-named sections, and emits them in
canonical Keep-a-Changelog order.

Idempotent — safe to re-run on stacked conflicts.

Usage:
    python3 scripts/changelog-union-merge.py
    git add CHANGELOG.md && git commit --no-edit
"""
import re
from pathlib import Path

CANONICAL_ORDER = [
    "Fixed", "Added", "Changed", "Removed", "Deprecated", "Security", "Test infra"
]

def split_sections(chunk):
    """Return list of (section_name, [content_lines]) preserving order."""
    sections = []
    cur = None
    for line in chunk.splitlines(keepends=True):
        if line.startswith("### "):
            cur = (line.strip()[4:], [])
            sections.append(cur)
        elif cur is None:
            if not sections or sections[0][0] != "_preamble_":
                sections.insert(0, ("_preamble_", []))
            sections[0][1].append(line)
        else:
            cur[1].append(line)
    return sections


def main():
    p = Path("CHANGELOG.md")
    text = p.read_text()

    n_fixed = 0
    while "<<<<<<< " in text:
        m = re.search(
            r'<<<<<<< [^\n]+\n(.*?)=======\n(.*?)>>>>>>> [^\n]+\n',
            text, re.DOTALL
        )
        if not m:
            break

        side_a = m.group(1).rstrip() + "\n"
        side_b = m.group(2).rstrip() + "\n"

        combined = {}
        seen_order = []
        for name, lines in split_sections(side_a) + split_sections(side_b):
            if name == "_preamble_":
                continue
            if name not in combined:
                combined[name] = []
                seen_order.append(name)
            combined[name].extend(lines)

        merged = ""
        for name in CANONICAL_ORDER:
            if name in combined:
                body = "".join(combined[name]).rstrip() + "\n\n"
                merged += f"### {name}\n{body}"
        # Emit any sections that don't fit the canonical order (defensive)
        for name in seen_order:
            if name not in CANONICAL_ORDER:
                body = "".join(combined[name]).rstrip() + "\n\n"
                merged += f"### {name}\n{body}"

        text = text[:m.start()] + merged + text[m.end():]
        n_fixed += 1

    p.write_text(text)
    remaining = text.count("<<<<<<<")
    print(f"Merged {n_fixed} conflict block(s). Markers remaining: {remaining}")
    if remaining:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
