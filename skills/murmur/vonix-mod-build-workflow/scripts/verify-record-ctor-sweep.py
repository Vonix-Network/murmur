#!/usr/bin/env python3
"""
verify-record-ctor-sweep.py — verify every reconstruction of a Java record
in a target file threads all N fields in canonical positional order.

Companion to vonix-mod-build-workflow/references/record-ctor-sweep-audit.md.

Given:
  - The canonical field list of the record (from the record header).
  - A target .java file containing `new <Qualified>.<RecordName>(...)`
    invocations, typically inside a `switch` statement.

Verifies for each invocation:
  - Arg count == len(canonical)
  - Exactly one mutating arg (parseBool/parseInt/parseLong/some literal)
  - The mutating arg's index matches canonical.index(field_from_case_key)
    (only when the surrounding line has `case "prefix.<field>"`)
  - Every non-mutating slot at index i references `a.<canonical[i]>()`
    or the target-var-name prefix passed via --var (default 'a').

Exit code:
  0 → all invocations pass
  1 → at least one defect

Usage:
  python3 verify-record-ctor-sweep.py \
      --file mc-1.21.1/neoforge/.../GuardianCommands.java \
      --record 'GuardianConfig.Actions' \
      --canonical logBlocks,logContainers,logItems,...,mixinHotEvents \
      --case-prefix 'actions.' \
      --var a

For a case-arm-free file (e.g. PerWorldConfigStore.merge), omit --case-prefix;
the script then only verifies arg count and getter identity, not mutation
position (because there's no mutation).

The canonical list can also be supplied via --canonical-file <path> with one
field per line, which is friendlier for 32-arg records.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--file", required=True, type=Path,
                   help="Target .java file to audit")
    p.add_argument("--record", required=True,
                   help="Qualified record name, e.g. 'GuardianConfig.Actions'")
    p.add_argument("--canonical", default=None,
                   help="Comma-separated canonical field list")
    p.add_argument("--canonical-file", default=None, type=Path,
                   help="File with one canonical field name per line")
    p.add_argument("--case-prefix", default=None,
                   help="Prefix of case keys, e.g. 'actions.'; enables "
                        "mutation-index checking")
    p.add_argument("--var", default="a",
                   help="Source variable prefix for non-mutating getters "
                        "(default 'a', matches VG cell code style)")
    return p.parse_args()


def load_canonical(args: argparse.Namespace) -> list[str]:
    if args.canonical_file:
        return [line.strip() for line in args.canonical_file.read_text().splitlines()
                if line.strip() and not line.startswith("#")]
    if args.canonical:
        return [s.strip() for s in args.canonical.split(",") if s.strip()]
    sys.exit("ERROR: must supply --canonical or --canonical-file")


def split_top_level_args(body: str) -> list[str]:
    """Split a ctor arg body on top-level commas, respecting nested parens."""
    args, depth, buf = [], 0, ""
    for ch in body:
        if ch == "(":
            depth += 1
            buf += ch
        elif ch == ")":
            depth -= 1
            buf += ch
        elif ch == "," and depth == 0:
            args.append(buf.strip())
            buf = ""
        else:
            buf += ch
    if buf.strip():
        args.append(buf.strip())
    return args


MUTATING_MARKERS = ("parseBool(", "parseInt(", "parseLong(", "parseDouble(")


def is_mutating(arg: str) -> bool:
    return any(m in arg for m in MUTATING_MARKERS)


def main() -> int:
    args = parse_args()
    canonical = load_canonical(args)
    text = args.file.read_text()

    # Match a case line + the ctor invocation on the same or following line.
    # We look for `new <record>(...)` in each hit.
    record_escaped = re.escape(args.record)
    pattern = re.compile(
        rf'(?:case\s+"([^"]+)"[^\n]*)?new {record_escaped}\(([^;]+?)\)\s*\)?\s*;',
        re.DOTALL,
    )

    defects = 0
    total = 0
    for m in pattern.finditer(text):
        total += 1
        case_key = m.group(1) or "(no case)"
        body = m.group(2)
        # Trim any trailing wrapper-paren fragment from `withActions(c, new .Actions(...))`
        # by rebalancing: find the ctor's own close-paren
        depth = 1
        for i, ch in enumerate(body):
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    body = body[:i]
                    break
        parts = split_top_level_args(body)

        # Check arg count
        if len(parts) != len(canonical):
            print(f"[DEFECT] {case_key}: nargs={len(parts)} expected={len(canonical)}")
            defects += 1
            continue

        # Find mutating args
        mut_indices = [i for i, a in enumerate(parts) if is_mutating(a)]

        # Mutation-position check (only when case-prefix supplied)
        if args.case_prefix and case_key.startswith(args.case_prefix):
            field = case_key[len(args.case_prefix):]
            if field not in canonical:
                print(f"[WARN] {case_key}: field '{field}' not in canonical list")
                continue
            expected_idx = canonical.index(field)
            if len(mut_indices) != 1:
                print(f"[DEFECT] {case_key}: expected 1 mutating arg, got {len(mut_indices)}")
                defects += 1
                continue
            if mut_indices[0] != expected_idx:
                print(f"[DEFECT] {case_key}: mutant@{mut_indices[0]} "
                      f"expected@{expected_idx} (field='{field}')")
                defects += 1
                continue

        # Getter-identity check for non-mutating slots
        slot_defects = []
        for i, arg in enumerate(parts):
            if i in mut_indices:
                continue
            expected_getter = f"{args.var}.{canonical[i]}()"
            if expected_getter not in arg:
                slot_defects.append((i, canonical[i], arg))
        if slot_defects:
            print(f"[DEFECT] {case_key}: getter-identity mismatches:")
            for i, exp_field, got in slot_defects:
                print(f"    slot {i}: expected {args.var}.{exp_field}() got {got!r}")
            defects += 1
            continue

        print(f"[OK]     {case_key}: nargs={len(parts)} mutant@{mut_indices}")

    print()
    print(f"total invocations: {total}")
    print(f"defects: {defects}")
    return 1 if defects else 0


if __name__ == "__main__":
    sys.exit(main())
