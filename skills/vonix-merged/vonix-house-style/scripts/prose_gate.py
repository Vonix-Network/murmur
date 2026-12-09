#!/usr/bin/env python3
"""Prose gate with per-genre allowances.

The upstream `avoid-ai-writing-gate.js` is all-or-nothing: it counts every detector finding
and has no way to allow one rule that a genre trips by design. A reference document full of
bare noun-phrase bullet lists is not slop, but `bullet-np-list` fires on every one of them and
the gate goes red on a document nobody would call machine-written. Red gates get disabled, so
the genre control has to live here.

  prose_gate.py <file> [<file> ...]
      --genre update|guide|release|reference|social   (default: update)
      --threshold N      override the genre's finding allowance
      --ignore TYPE      extra finding type to allow (repeatable)
      --json             machine-readable report
      --detector PATH    detector CLI (default: the sibling avoid-ai-writing skill)

Genre defaults — the count is the number of findings allowed in one file:

  update     2   player-facing announcement / wiki update page
  guide      3   staff guide, how-to, wiki article
  release    3   changelog, release notes, README summary
  reference  8   skill or reference doc; bullet lists and em dashes are structural here
  social     2   Discord embed, announcement copy, short post

Exit codes:
  1  fail — findings over the allowance
  0  pass
  2  the gate could not run (detector missing, unreadable input, bad args, or input the
     detector refuses to score — under 10 words, over the size cap, or unsupported script)

A pass says the draft is inside a genre-appropriate budget. It does not say the draft is good,
accurate, or ready to publish; those are separate reviews. A fragment under 10 words is never
scored: the upstream detector returns score 0 with `tooShort`, and reporting that as a pass is
the fail-open this wrapper exists to close. Gate the real draft.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from typing import Any, Dict, List, Optional

# Findings a genre legitimately produces, per genre. Everything else counts.
GENRE_DEFAULTS: Dict[str, Dict[str, Any]] = {
    "update": {"threshold": 2, "ignore": set(), "context": "marketing"},
    "guide": {"threshold": 3, "ignore": {"bullet-np-list"}, "context": "technical"},
    "release": {"threshold": 3, "ignore": {"bullet-np-list"}, "context": "technical"},
    "reference": {"threshold": 8, "ignore": {"bullet-np-list", "formatting", "em-dash"}, "context": "technical"},
    "social": {"threshold": 2, "ignore": set(), "context": "marketing"},
}


def find_detector(explicit: Optional[str]) -> Optional[str]:
    if explicit:
        return explicit if os.path.isfile(explicit) else None
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    probe = here
    for _ in range(5):
        probe = os.path.dirname(probe)
        candidates.append(os.path.join(probe, "writing", "avoid-ai-writing", "bin", "avoid-ai-writing.js"))
    candidates.append(os.path.expanduser("~/.hermes/skills/writing/avoid-ai-writing/bin/avoid-ai-writing.js"))
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return None


def analyze(detector: str, path: str, context: str) -> Dict[str, Any]:
    proc = subprocess.run(
        ["node", detector, "--context", context, "--source-mode", "rendered-markdown", path],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise RuntimeError("detector exited %d on %s: %s" % (proc.returncode, path, (proc.stderr or "").strip()[:300]))
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError("detector returned non-JSON for %s: %s" % (path, exc)) from exc


def main(argv: List[str]) -> int:
    p = argparse.ArgumentParser(add_help=True)
    p.add_argument("files", nargs="*")
    p.add_argument("--genre", default="update", choices=sorted(GENRE_DEFAULTS))
    p.add_argument("--threshold", type=int)
    p.add_argument("--ignore", action="append", default=[])
    p.add_argument("--json", action="store_true")
    p.add_argument("--detector")
    args = p.parse_args(argv)

    if not args.files:
        print("prose_gate: give at least one file", file=sys.stderr)
        return 2

    detector = find_detector(args.detector)
    if not detector:
        print("prose_gate: avoid-ai-writing detector not found; install the writing skill", file=sys.stderr)
        return 2

    spec = GENRE_DEFAULTS[args.genre]
    threshold = args.threshold if args.threshold is not None else spec["threshold"]
    ignored = set(spec["ignore"]) | set(args.ignore)

    results = []
    failed = 0
    for path in args.files:
        try:
            data = analyze(detector, path, spec["context"])
        except (RuntimeError, subprocess.TimeoutExpired, OSError) as exc:
            print("prose_gate: %s" % exc, file=sys.stderr)
            return 2
        # The detector refuses to score short or oversized input and returns score 0 with a
        # flag. Counting that as a pass is the fail-open this wrapper exists to prevent.
        if data.get("tooShort") or data.get("tooLong") or data.get("unsupportedScript"):
            reason = "tooShort" if data.get("tooShort") else ("tooLong" if data.get("tooLong") else "unsupportedScript")
            words = (data.get("stats") or {}).get("wordCount")
            print(
                "prose_gate: %s cannot be scored (%s, %s words). Write at least 10 words of prose "
                "and gate the real draft, not a fragment." % (path, reason, words),
                file=sys.stderr,
            )
            return 2
        issues = [i for i in (data.get("issues") or []) if str(i.get("type") or "") not in ignored]
        allowed = [i for i in (data.get("issues") or []) if str(i.get("type") or "") in ignored]
        ok = len(issues) <= threshold
        if not ok:
            failed += 1
        results.append(
            {
                "file": path,
                "score": data.get("score"),
                "genre": args.genre,
                "counted": len(issues),
                "allowed": len(allowed),
                "threshold": threshold,
                "status": "PASS" if ok else "FAIL",
                "findings": [
                    {
                        "type": i.get("type"),
                        "text": i.get("text"),
                        "severity": i.get("severity"),
                        "suggestion": i.get("suggestion"),
                    }
                    for i in issues
                ],
                "allowed_types": sorted({str(i.get("type")) for i in allowed}),
            }
        )

    if args.json:
        json.dump({"genre": args.genre, "threshold": threshold, "failed": failed, "files": results}, sys.stdout, indent=2)
        print()
    else:
        for r in results:
            extra = ""
            if r["allowed"]:
                extra = " (+%d allowed: %s)" % (r["allowed"], ", ".join(r["allowed_types"]))
            print("%s %s — %d/%d finding(s)%s" % (r["status"], r["file"], r["counted"], r["threshold"], extra))
            for f in r["findings"][:8]:
                hint = f.get("suggestion")
                print("   [%s] %s%s" % (f["type"], (f.get("text") or "")[:70], (" -> " + str(hint)) if hint else ""))
        print("%s — %d file(s), genre %s, allowance %d" % ("FAIL" if failed else "PASS", len(results), args.genre, threshold))

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
