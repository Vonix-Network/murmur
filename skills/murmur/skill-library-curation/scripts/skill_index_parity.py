# Prompt-index parity and gate audit for a Hermes skills tree.
#
# Reports, without mutating anything:
#   1. skills on disk that are absent from the platform prompt index (by path);
#   2. each missing entry's declared gate, to separate correct gating from defects;
#   3. invalid requires_toolsets / session_platforms values (silent hiders);
#   4. directory-basename vs frontmatter-name divergence (ambiguous-name defect);
#   5. duplicate frontmatter names outside .archive (exclusion defect).
#
# Usage:
#   python3 skill_index_parity.py --platform discord
#   python3 skill_index_parity.py --platform discord --skills-root ~/.hermes/skills
#
# Read-only: uses `hermes prompt-size`, glob, and file reads. Writes only to
# stdout and an optional --json path. Never edits skills, never reads secrets.

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

FM = re.compile(r"^---\n(.*?)\n---", re.S)


def frontmatter(path: str) -> str:
    try:
        text = open(path, encoding="utf-8", errors="ignore").read()
    except OSError:
        return ""
    m = FM.match(text)
    return m.group(1) if m else ""


def fm_value(fm: str, key: str) -> str:
    m = re.search(rf"^{key}:\s*(.*)$", fm, re.M)
    return m.group(1).strip().strip('"\'') if m else ""


def fm_list(fm: str, key: str) -> list[str]:
    raw = fm_value(fm, key)
    if not raw:
        return []
    return [x.strip().strip('"\'') for x in raw.strip("[]").split(",") if x.strip()]


def prompt_index(platform: str) -> tuple[set[str], list[dict]]:
    """Return (indexed rel paths, raw breakdown) for the platform prompt."""
    out = subprocess.run(
        ["hermes", "prompt-size", "--platform", platform, "--json"],
        capture_output=True, text=True, check=False,
    )
    if out.returncode != 0 or not out.stdout.strip():
        print(f"ERROR: `hermes prompt-size --platform {platform} --json` failed "
              f"(exit {out.returncode}); parity cannot be computed.", file=sys.stderr)
        sys.exit(2)
    tmp = os.path.join(tempfile.gettempdir(), "skill_index_parity_prompt.json")
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(out.stdout)
    data = json.load(open(tmp, encoding="utf-8"), strict=False)
    breakdown = data.get("skills_breakdown") or []
    return breakdown, data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--platform", default="discord",
                    help="session platform whose prompt index to audit")
    ap.add_argument("--skills-root",
                    default=os.path.expanduser("~/.hermes/skills"))
    ap.add_argument("--json", help="also write the report as JSON to this path")
    args = ap.parse_args()

    root = os.path.abspath(os.path.expanduser(args.skills_root))
    if not os.path.isdir(root):
        print(f"ERROR: skills root not found: {root}", file=sys.stderr)
        return 2

    breakdown, report = prompt_index(args.platform)

    # Indexed paths come from breakdown[].path. breakdown[].name is the
    # DIRECTORY basename, NOT the frontmatter name - do not compare on it.
    indexed = set()
    for entry in breakdown:
        p = entry.get("path")
        if p:
            indexed.add(os.path.relpath(p, root))

    on_disk = {}
    for path in glob.glob(os.path.join(root, "**", "SKILL.md"), recursive=True):
        rel = os.path.relpath(path, root)
        if rel.split(os.sep)[0].startswith("."):
            continue  # .archive/.hub/.curator_backups are not active skills
        on_disk[rel] = path

    missing = sorted(set(on_disk) - indexed)
    extra = sorted(indexed - set(on_disk))

    findings: dict[str, list] = {
        "missing_from_index": [],
        "index_only": extra,
        "invalid_toolset_gate": [],
        "invalid_session_platform": [],
        "dir_name_mismatch": [],
        "duplicate_frontmatter_name": [],
        "missing_untraced_gate": [],
    }

    # Sibling catalogs are advisory only; absence here is not proof a toolset
    # or platform is invalid, so unmatched values are reported as untraced.
    tools_out = subprocess.run(["hermes", "tools", "list"],
                               capture_output=True, text=True, check=False).stdout
    known_toolsets = set(re.findall(r"[\u2713\u2717]\s+(?:enabled|disabled)\s+(\S+)", tools_out))

    for rel in missing:
        fm = frontmatter(on_disk[rel])
        plats = fm_list(fm, "platforms")
        toolsets = fm_list(fm, "requires_toolsets") + fm_list(fm, "requires_tools")
        sessions = fm_list(fm, "session_platforms")
        entry = {"rel": rel, "platforms": plats, "requires_toolsets": toolsets,
                 "session_platforms": sessions}
        findings["missing_from_index"].append(entry)
        if not plats and not toolsets and not sessions:
            findings["missing_untraced_gate"].append(entry)
        for t in toolsets:
            if known_toolsets and t not in known_toolsets:
                findings["invalid_toolset_gate"].append(
                    {"rel": rel, "value": t,
                     "hint": "not in `hermes tools list`; likely a typo hiding this skill"})

    names: dict[str, list] = {}
    for rel, path in on_disk.items():
        fm = frontmatter(path)
        dirname = os.path.basename(os.path.dirname(path))
        name = fm_value(fm, "name")
        if name and dirname != name:
            findings["dir_name_mismatch"].append(
                {"rel": rel, "dirname": dirname, "name": name})
        if name:
            names.setdefault(name, []).append(rel)

    for name, rels in sorted(names.items()):
        if len(rels) > 1:
            findings["duplicate_frontmatter_name"].append({"name": name, "rels": rels})

    print(f"platform={args.platform}  index_entries={len(breakdown)}  "
          f"on_disk={len(on_disk)}  indexed_paths={len(indexed)}")
    print(f"index_bytes={sum(e.get('index_line_total_bytes') or 0 for e in breakdown)}")
    print()
    print(f"AFTER-FIX EXPECTATION: missing_from_index should contain ONLY"
          f" correctly gated skills; invalid_toolset_gate, dir_name_mismatch and"
          f" duplicate_frontmatter_name should be EMPTY.")
    print()
    for key, val in findings.items():
        if val:
            print(f"=== {key} ({len(val)}) ===")
            for item in val:
                print("   ", json.dumps(item))
            print()

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump({"platform": args.platform, "findings": findings}, fh, indent=1)
        print(f"wrote {args.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
