#!/usr/bin/env python3
"""
Java ctor arity sweep — flag every `new Foo(...)` call whose top-level arg count
does not match the canonical arity.

Use case: auditing a canonical-constructor refactor in a Java `record`-heavy
codebase where sub-records widened over release history and back-compat
overloads silently drop new fields. Run this to enumerate every leak call
site codebase-wide, then compare against declared record ctors.

The scanner uses balanced-paren depth tracking so nested calls, generics, and
argument lists containing commas inside parens/brackets/braces do not confuse
the comma count.

Usage:
    python3 java_ctor_arity_sweep.py <root-dir> <ClassName> <canonical-arity>

    # Or import and call sweep() with a list of (pattern, canonical_arities_set).

Examples:
    # Every outer GuardianConfig ctor whose arity != 12
    python3 java_ctor_arity_sweep.py . GuardianConfig 12

    # Every Actions sub-record ctor whose arity != 32
    python3 java_ctor_arity_sweep.py . GuardianConfig.Actions 32

The output is `file:line<TAB>arg_count` per offending call site — pipe to
sort/uniq or into a report table.
"""
from __future__ import annotations

import glob
import os
import re
import sys
from typing import Iterable


def count_toplevel_args(s: str) -> int:
    """Count top-level comma-separated args in a ctor argument list.

    `s` is the substring between the outer `(` and matching `)`, exclusive.
    Nested (), [], {} are treated as opaque — commas inside them do not count.
    Returns 0 for an empty/whitespace-only arg list, else 1 + (top-level commas).
    """
    if not s.strip():
        return 0
    depth = 0
    cnt = 1
    for c in s:
        if c in "([{":
            depth += 1
        elif c in ")]}":
            depth -= 1
        elif c == "," and depth == 0:
            cnt += 1
    return cnt


def find_ctor_calls(path: str, pattern: re.Pattern) -> list[tuple[int, int]]:
    """Return [(line_number, arg_count), ...] for every ctor match in `path`."""
    try:
        with open(path, "r", errors="ignore") as f:
            src = f.read()
    except OSError:
        return []
    out: list[tuple[int, int]] = []
    for m in pattern.finditer(src):
        # m.end() sits just after the opening `(`; walk forward tracking depth
        # until we close the outer paren.
        i = m.end()
        depth = 1
        n = len(src)
        while i < n and depth > 0:
            c = src[i]
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            i += 1
        inner = src[m.end() : i - 1]
        line = src[: m.start()].count("\n") + 1
        out.append((line, count_toplevel_args(inner)))
    return out


def sweep(
    root: str,
    class_name: str,
    canonical_arities: Iterable[int],
    exclude_paths: Iterable[str] = ("/build/", "/.gradle/", "/out/"),
) -> list[tuple[str, int, int]]:
    """Scan every .java file under `root` for `new <class_name>(...)` calls
    whose top-level arity is not in `canonical_arities`.

    Returns a list of (path, line, arg_count) tuples.
    """
    # Escape dots in class_name so `Foo.Bar` matches only literal `Foo.Bar(`.
    escaped = re.escape(class_name)
    pattern = re.compile(rf"new\s+{escaped}\s*\(")
    canonical = set(canonical_arities)
    excludes = tuple(exclude_paths)
    results: list[tuple[str, int, int]] = []
    for jf in glob.glob(os.path.join(root, "**", "*.java"), recursive=True):
        if any(x in jf for x in excludes):
            continue
        for line, cnt in find_ctor_calls(jf, pattern):
            if cnt not in canonical:
                results.append((jf, line, cnt))
    return results


def main(argv: list[str]) -> int:
    if len(argv) < 4:
        print(__doc__, file=sys.stderr)
        return 2
    root = argv[1]
    class_name = argv[2]
    try:
        canonical = {int(x) for x in argv[3].split(",")}
    except ValueError:
        print(
            f"error: canonical arity must be an int (or comma-separated list); got {argv[3]!r}",
            file=sys.stderr,
        )
        return 2
    hits = sweep(root, class_name, canonical)
    for path, line, cnt in hits:
        print(f"{path}:{line}\t{cnt}")
    # Exit 1 when leaks are found so this composes into shell pipelines.
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
