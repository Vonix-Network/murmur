#!/usr/bin/env python3
"""Design-slop gate: deterministic Impeccable detector scan with a baseline budget.

Wraps the Impeccable engine's `detect --json` so a repo can fail on design slop the
same way it fails on a broken test.

  design_slop_gate.py <target> [<target> ...]
      [--category slop|quality|all]   (default: slop)
      [--severity error|warning]      (default: warning; "warning" = all)
      [--budget N]                    (default: 0 findings allowed)
      [--baseline FILE]               JSON baseline from --write-baseline; findings
                                      already recorded there do not count
      [--write-baseline FILE]         record current findings as the accepted set
      [--engine PATH]                 launcher to use (default: resolved from this
                                      skill's sibling impeccable skill, then PATH)
      [--json]                        machine-readable report on stdout
      [--timeout S]                   per-scan timeout (default 300)

Exit codes:
  0  pass — no finding above the allowance (also 0 after a successful --write-baseline)
  1  the scan could not run (engine missing, unscannable target, timeout)
  2  fail — findings above the allowance

A target may be a directory, a source file, or an http(s) URL. Source files get the
pattern rules only; URL targets also get the rendered-page rules (contrast, tiny text),
so a UI gate that claims to cover contrast must scan the running dev server, not src/.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from typing import Any, Dict, List, Optional

SEVERITY_ORDER = {"warning": 1, "error": 2}


def find_engine(explicit: Optional[str]) -> Optional[str]:
    if explicit:
        return explicit if os.path.isfile(explicit) else None
    here = os.path.dirname(os.path.abspath(__file__))
    # this skill lives at <skills-root>/<category>/<this-skill>/scripts/, and the
    # impeccable skill at <skills-root>/design/impeccable/. Walk up rather than
    # counting levels, so a re-categorised skill still resolves.
    candidates = []
    probe = here
    for _ in range(5):
        probe = os.path.dirname(probe)
        candidates.append(os.path.join(probe, "design", "impeccable", "scripts", "impeccable"))
        candidates.append(os.path.join(probe, "impeccable", "scripts", "impeccable"))
    candidates.append(os.path.expanduser("~/.hermes/skills/design/impeccable/scripts/impeccable"))
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return shutil.which("impeccable")


def finding_key(f: Dict[str, Any]) -> str:
    return "|".join(
        [
            str(f.get("antipattern") or ""),
            os.path.basename(str(f.get("file") or "")),
            str(f.get("line") or ""),
        ]
    )


def scan(engine: str, target: str, timeout: int) -> List[Dict[str, Any]]:
    proc = subprocess.run(
        [engine, "detect", "--json", target],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    # 0 = clean, 2 = findings, 1 = a target could not be scanned
    if proc.returncode == 1:
        raise RuntimeError(
            "impeccable could not scan %r: %s" % (target, (proc.stderr or proc.stdout).strip()[:400])
        )
    out = (proc.stdout or "").strip()
    if not out:
        # A clean scan still prints a JSON array; empty output is not a pass.
        if proc.returncode == 0:
            return []
        raise RuntimeError("impeccable produced no output for %r" % target)
    try:
        data = json.loads(out)
    except json.JSONDecodeError as exc:
        raise RuntimeError("impeccable returned non-JSON for %r: %s" % (target, exc)) from exc
    if isinstance(data, dict):
        data = data.get("findings") or data.get("results") or []
    if not isinstance(data, list):
        raise RuntimeError("unexpected detector payload for %r" % target)
    return [f for f in data if isinstance(f, dict)]


def main(argv: List[str]) -> int:
    p = argparse.ArgumentParser(add_help=True)
    p.add_argument("targets", nargs="*")
    p.add_argument("--category", default="slop", choices=["slop", "quality", "all"])
    p.add_argument("--severity", default="warning", choices=["warning", "error"])
    p.add_argument("--budget", type=int, default=0)
    p.add_argument("--baseline")
    p.add_argument("--write-baseline")
    p.add_argument("--engine")
    p.add_argument("--json", action="store_true")
    p.add_argument("--timeout", type=int, default=300)
    args = p.parse_args(argv)

    if not args.targets:
        print("design_slop_gate: give at least one target", file=sys.stderr)
        return 1

    engine = find_engine(args.engine)
    if not engine:
        print(
            "design_slop_gate: no impeccable engine found. Install the impeccable skill "
            "or pass --engine <path-to-launcher>.",
            file=sys.stderr,
        )
        return 1

    try:
        found: List[Dict[str, Any]] = []
        for target in args.targets:
            found.extend(scan(engine, target, args.timeout))
    except (RuntimeError, subprocess.TimeoutExpired) as exc:
        print("design_slop_gate: %s" % exc, file=sys.stderr)
        return 1

    floor = SEVERITY_ORDER.get(args.severity, 1)
    kept = [
        f
        for f in found
        if args.category == "all" or str(f.get("category") or "") == args.category
    ]
    kept = [f for f in kept if SEVERITY_ORDER.get(str(f.get("severity") or "warning"), 1) >= floor]

    accepted = set()
    if args.baseline and os.path.isfile(args.baseline):
        try:
            with open(args.baseline, "r", encoding="utf-8") as fh:
                payload = json.load(fh)
            accepted = {str(k) for k in (payload.get("accepted") or [])}
        except (OSError, json.JSONDecodeError) as exc:
            print("design_slop_gate: cannot read baseline %s: %s" % (args.baseline, exc), file=sys.stderr)
            return 1

    keys = [finding_key(f) for f in kept]
    new = [f for f, k in zip(kept, keys) if k not in accepted]

    if args.write_baseline:
        try:
            with open(args.write_baseline, "w", encoding="utf-8") as fh:
                json.dump({"accepted": sorted(set(keys))}, fh, indent=2)
                fh.write("\n")
        except OSError as exc:
            print("design_slop_gate: cannot write baseline: %s" % exc, file=sys.stderr)
            return 1

    failed = len(new) > args.budget and not args.write_baseline
    if args.write_baseline:
        print(
            "baseline written: %s (%d finding(s) recorded as accepted)" % (args.write_baseline, len(set(keys))),
            file=sys.stderr,
        )
    report = {
        "engine": os.path.basename(engine),
        "targets": args.targets,
        "category": args.category,
        "severity_floor": args.severity,
        "total_findings": len(found),
        "counted": len(kept),
        "baselined": len(kept) - len(new),
        "new": len(new),
        "budget": args.budget,
        "status": "BASELINE_WRITTEN" if args.write_baseline else ("FAIL" if failed else "PASS"),
        "findings": [
            {
                "rule": f.get("antipattern"),
                "severity": f.get("severity"),
                "file": f.get("file"),
                "line": f.get("line"),
                "snippet": f.get("snippet"),
            }
            for f in new
        ],
    }

    if args.json:
        json.dump(report, sys.stdout, indent=2)
        print()
    else:
        for f in new:
            loc = "%s:%s" % (f.get("file"), f.get("line") or "?")
            print("FAIL %s  [%s]  %s" % (loc, f.get("antipattern"), (f.get("snippet") or "")[:100]))
        extra = ""
        if report["baselined"]:
            extra = " (%d baselined)" % report["baselined"]
        print(
            "%s %d new finding(s) in %s, budget %d%s"
            % (report["status"], len(new), ", ".join(args.targets), args.budget, extra)
        )

    return 2 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
