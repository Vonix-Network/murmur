#!/usr/bin/env python3
"""Multi-file union-merge for parallel-subagent wave integration.

Handles two common shared-file collision shapes from N-way subagent fan-outs:

1. JSON registries (e.g. `vg.mixins.json`, plugin config lists) — parses both
   sides as JSON, unions the specified array field, sorts + dedups.

2. Java bridge files (e.g. `NeoForgeMixinBridge.java`, `Sentinel.java`) —
   extracts missing imports, public static constants, and public static
   methods from theirs, splices them into ours.

Preconditions:
  - You are mid-`git merge` with unresolved conflicts.
  - Additions from each subagent are semantically disjoint (no two subagents
    added a method with the same name but different bodies).

Invocation:
    python3 scripts/merge-union.py

Then:
    git add <resolved files>
    git commit --no-edit  # or with a merge-resolution message

PITFALLS the script does NOT auto-fix (grep for these after running):
  - Frozen registry sets (e.g. `Sentinel.ALL`) will not get `s.add(NEW_CONST)`
    added to their static block. See references/multi-file-union-merge.md.
  - Guardian.java or other hot files with overlapping method blocks —
    git may drop one side's additions wholesale. Verify by compile.

Configure ARRAY_FIELDS_TO_UNION for the JSON schema you're merging.
"""
from __future__ import annotations
import json
import re
import subprocess
import sys

# JSON fields to union-merge (extend for your project schema)
ARRAY_FIELDS_TO_UNION = ("mixins", "plugins", "listeners", "commands")


def sh(*args) -> str:
    return subprocess.check_output(args).decode()


def stage(path: str, s: int) -> str | None:
    try:
        return subprocess.check_output(["git", "show", f":{s}:{path}"]).decode()
    except subprocess.CalledProcessError:
        return None


def union_json(path: str, ours: str, theirs: str) -> tuple[bool, str]:
    """Union-merge a JSON file. Returns (success, message)."""
    try:
        ours_j = json.loads(ours)
        theirs_j = json.loads(theirs)
    except json.JSONDecodeError as e:
        return False, f"json parse failed: {e}"

    unions_applied = []
    for field in ARRAY_FIELDS_TO_UNION:
        if field in ours_j and field in theirs_j:
            merged = sorted(set(ours_j[field]) | set(theirs_j[field]))
            ours_j[field] = merged
            unions_applied.append(f"{field}={len(merged)}")

    with open(path, "w") as f:
        json.dump(ours_j, f, indent=2)
    return True, f"JSON MERGE {path}: {', '.join(unions_applied)}"


def _extract_block(name: str, source: str, kind: str) -> str | None:
    """Extract a method or constant declaration from source.

    kind='method': matches `public static <T> <name>(`; scans forward for
        balanced braces to find the closing brace.
    kind='const': matches `public static final <T> <name>`; scans forward
        for the first ';'.
    Includes any preceding javadoc/line-comments/blank lines.
    """
    lines = source.split("\n")
    if kind == "method":
        pat = rf"public static \w+ {re.escape(name)}\("
    elif kind == "const":
        pat = rf"(?:public|private) static final [\w<>\[\]]+ {re.escape(name)}"
    else:
        return None

    for i, l in enumerate(lines):
        if not re.search(pat, l):
            continue
        depth = 0
        started = False
        for j in range(i, len(lines)):
            depth += lines[j].count("{") - lines[j].count("}")
            if "{" in lines[j]:
                started = True
            # for const, scan for terminating semicolon on a line without
            # having yet opened a brace
            if kind == "const" and not started and ";" in lines[j]:
                jstart = i
                for k in range(i - 1, -1, -1):
                    s = lines[k].strip()
                    if s.startswith(("*", "/**", "*/", "//")) or s == "":
                        jstart = k
                        continue
                    break
                return "\n".join(lines[jstart : j + 1])
            if started and depth == 0:
                jstart = i
                for k in range(i - 1, -1, -1):
                    s = lines[k].strip()
                    if s.startswith(("*", "/**", "*/", "//")) or s == "":
                        jstart = k
                        continue
                    break
                return "\n".join(lines[jstart : j + 1])
    return None


def union_java(path: str, ours: str, theirs: str) -> tuple[bool, str]:
    """Union-merge a Java source file. Returns (success, message)."""
    ours_imports = set(re.findall(r"^import [^;]+;", ours, re.M))
    theirs_imports = set(re.findall(r"^import [^;]+;", theirs, re.M))
    missing_imports = theirs_imports - ours_imports

    ours_methods = set(re.findall(r"public static \w+ (\w+)\(", ours))
    theirs_methods = set(re.findall(r"public static \w+ (\w+)\(", theirs))
    missing_methods = theirs_methods - ours_methods

    ours_consts = set(
        re.findall(r"(?:public|private) static final [\w<>\[\]]+ (\w+)", ours)
    )
    theirs_consts = set(
        re.findall(r"(?:public|private) static final [\w<>\[\]]+ (\w+)", theirs)
    )
    missing_consts = theirs_consts - ours_consts

    result = ours
    injected = []

    if missing_imports:
        last_import_end = 0
        for m in re.finditer(r"^import [^;]+;", result, re.M):
            last_import_end = m.end()
        result = (
            result[:last_import_end]
            + "\n"
            + "\n".join(sorted(missing_imports))
            + result[last_import_end:]
        )
        injected.append(f"{len(missing_imports)} imports")

    for name in sorted(missing_consts):
        code = _extract_block(name, theirs, "const")
        if code is None:
            continue
        # Insert AFTER first existing constant declaration inside class body,
        # NOT before class opening brace (would produce top-level syntax
        # errors). Find first `    public static final` or `    private
        # static final` inside the class.
        anchor_match = re.search(
            r"^    (?:public|private) static final [\w<>\[\]]+ \w+", result, re.M
        )
        if anchor_match:
            # Insert right after the line containing this anchor
            line_end = result.find("\n", anchor_match.end())
            if line_end < 0:
                line_end = len(result)
            result = result[: line_end + 1] + code + "\n" + result[line_end + 1 :]
            injected.append(f"const {name}")
        else:
            # No existing constants — WARN, let human handle
            injected.append(f"const {name} SKIPPED (no anchor)")

    for name in sorted(missing_methods):
        code = _extract_block(name, theirs, "method")
        if code is None:
            continue
        # Inject before class's final closing brace
        last_brace = result.rfind("\n}")
        if last_brace < 0:
            continue
        indented = code.strip().replace("\n", "\n    ")
        result = result[:last_brace] + "\n    " + indented + "\n" + result[last_brace:]
        injected.append(f"method {name}")

    with open(path, "w") as f:
        f.write(result)
    return True, f"JAVA MERGE {path}: {', '.join(injected) if injected else 'no-op'}"


def main() -> int:
    conflicted = sh("git", "diff", "--name-only", "--diff-filter=U").strip().split("\n")
    conflicted = [p for p in conflicted if p]
    if not conflicted:
        print("no conflicts")
        return 0

    print(f"conflicted files: {len(conflicted)}")
    for path in conflicted:
        print(f"  {path}")
    print()

    for path in conflicted:
        ours = stage(path, 2)
        theirs = stage(path, 3)
        if ours is None or theirs is None:
            print(f"SKIP {path} — could not read stages 2/3")
            continue

        if path.endswith(".json"):
            ok, msg = union_json(path, ours, theirs)
        elif path.endswith(".java"):
            ok, msg = union_java(path, ours, theirs)
        else:
            print(f"SKIP {path} — unknown file type")
            continue
        print(msg)

    # Validation pass
    print()
    remaining = []
    for path in conflicted:
        try:
            content = open(path).read()
        except FileNotFoundError:
            continue
        if any(m in content for m in ("<<<<<<<", ">>>>>>>")):
            remaining.append(path)
            continue
        if re.search(r"^={7}$", content, re.M):
            remaining.append(path)
    if remaining:
        print(f"⚠️  files still have conflict markers: {remaining}")
        return 1
    print("all conflicts resolved")
    return 0


if __name__ == "__main__":
    sys.exit(main())
