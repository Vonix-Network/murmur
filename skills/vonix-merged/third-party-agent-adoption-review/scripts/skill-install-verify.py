#!/usr/bin/env python3
"""Verify installed Hermes skill directories: frontmatter, link closure, path leaks.

Dependency-free (no PyYAML, no network). Per skill directory it checks:
  1. SKILL.md exists and opens with a `---` frontmatter block
  2. `name` and `description` both present; `name` matches the directory
  3. a plain (unquoted) `description` containing `: ` — the silent YAML break that drops the
     skill from `hermes skills list` with no error message anywhere
  4. every relative markdown link resolves on disk
  5. no scratch/tmp absolute paths left over from a review clone
  6. no `__pycache__` / `.pyc` bytecode

Usage:
  skill-install-verify.py <skill-dir> [<skill-dir> ...]
  skill-install-verify.py --root <profile-skills-root>   # every SKILL.md below it

`LINK` deliberately needs no nested parenthetical handling: skill docs write prose links. A
one-level-deep `(...)` would need a parser, and a regex that half-parses produces false dangles.

Exit: 0 clean, 1 findings, 2 usage error.
Always follow with `hermes skills list | grep -E '<names>'` — listing is the real load gate.
"""

from __future__ import annotations

import os
import re
import sys

LINK = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
SKIP_LINK_PREFIX = ("http://", "https://", "mailto:", "/", "#")
LEAK = re.compile(r"(cache/scratch|/tmp/|\.hermes/skills/)")
TEXT_EXT = {".md", ".py", ".js", ".mjs", ".cjs", ".ts", ".sh", ".yaml", ".yml", ".json", ".txt"}


def read_frontmatter(path: str):
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    out = []
    for line in lines[1:]:
        if line.strip() == "---":
            return out
        out.append(line)
    return None


def check_skill(skill_dir: str) -> list[str]:
    problems: list[str] = []
    name = os.path.basename(os.path.normpath(skill_dir))
    skill_md = os.path.join(skill_dir, "SKILL.md")
    if not os.path.isfile(skill_md):
        return [f"no SKILL.md in {skill_dir}"]

    fm = read_frontmatter(skill_md)
    if fm is None:
        problems.append("SKILL.md has no --- frontmatter block")
    else:
        fields = {}
        for line in fm:
            m = re.match(r"^(name|description):\s*(.*)$", line)
            if m:
                fields[m.group(1)] = m.group(2)
        for key in ("name", "description"):
            if not fields.get(key, "").strip():
                problems.append(f"frontmatter missing {key}")
        declared = fields.get("name", "").strip().strip('"').strip("'")
        if declared and declared != name:
            problems.append(f"name '{declared}' does not match directory '{name}'")
        raw = fields.get("description", "").strip()
        if raw and raw[0] not in "\"'" and ": " in raw:
            problems.append(
                "unquoted description contains ': ' — invalid YAML plain scalar; "
                "the skill silently drops out of `hermes skills list`. Wrap it in double quotes."
            )

    for dirpath, dirnames, filenames in os.walk(skill_dir):
        if "__pycache__" in dirnames:
            problems.append(f"bytecode junk: {os.path.relpath(os.path.join(dirpath, '__pycache__'), skill_dir)}")
        for fname in filenames:
            full = os.path.join(dirpath, fname)
            ext = os.path.splitext(fname)[1].lower()
            if ext == ".pyc":
                problems.append(f"bytecode junk: {os.path.relpath(full, skill_dir)}")
                continue
            if ext not in TEXT_EXT:
                continue
            try:
                with open(full, encoding="utf-8", errors="replace") as fh:
                    body = fh.read()
            except OSError:
                continue
            rel = os.path.relpath(full, skill_dir)
            if ext == ".md":
                for m in LINK.finditer(body):
                    target = m.group(1).split("#", 1)[0].strip()
                    if not target or target.startswith(SKIP_LINK_PREFIX):
                        continue
                    if "{" in target or "<" in target or target == "url":
                        continue
                    resolved = os.path.normpath(os.path.join(dirpath, target))
                    if not os.path.exists(resolved):
                        problems.append(f"dangling link in {rel}: {target}")
            for m in LEAK.finditer(body):
                hit = m.group(0)
                if hit.startswith(".hermes/skills/"):
                    # Only a leak when it names THIS skill's project-local layout: the body then
                    # tells a future session to read a path that does not exist in a profile.
                    if f".hermes/skills/{name}" not in body:
                        continue
                    problems.append(f"hardcoded project-local path in {rel}: .hermes/skills/{name}")
                    continue
                problems.append(f"path leak in {rel}: {hit}")
    return problems


def collect(root: str) -> list[str]:
    dirs = []
    for dirpath, _dirnames, filenames in os.walk(root):
        if "SKILL.md" in filenames:
            dirs.append(dirpath)
    return sorted(dirs)


def main(argv: list[str]) -> int:
    args = argv[1:]
    if not args:
        print(__doc__.strip())
        return 2
    if args[0] == "--root":
        if len(args) < 2 or not os.path.isdir(args[1]):
            print("skill-install-verify: --root needs an existing directory", file=sys.stderr)
            return 2
        targets = collect(args[1])
    else:
        targets = [a for a in args if os.path.isdir(a)]
    if not targets:
        print("skill-install-verify: no skill directories found", file=sys.stderr)
        return 2

    total = 0
    for skill_dir in targets:
        problems = check_skill(skill_dir)
        if problems:
            total += len(problems)
            print(f"FAIL {skill_dir}")
            for p in problems:
                print(f"  - {p}")
        else:
            print(f"OK   {os.path.basename(os.path.normpath(skill_dir))}")
    print(f"\n{len(targets)} skill(s) checked, {total} finding(s)")
    return 0 if total == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
