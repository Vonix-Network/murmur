#!/usr/bin/env python3
"""Coverage check for the 14 merged murmur skills (reference-based form).

Reports both metrics: verbatim purity (the original merge metric) and source
containment (the invariant — must be >= 99%, measured 100%).

Env:
  MURMUR_REPO            repo root (default: two dirs up from this file)
  SKILLSMERGE_CANDIDATES dir holding the bulk-merge candidate files (required)
  SKILLSMERGE_HERMES_ORO / SKILLSMERGE_HERMES_DEFAULT   source roots
"""
import json
import os
import sys
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOL_DIR))
from build_packet import CLUSTERS  # noqa: E402
from verbatim_check import coverage, norm  # noqa: E402

BUNDLE = Path(os.environ.get("MURMUR_REPO", TOOL_DIR.parents[1])) / "skills" / "murmur"
CANDIDATES = Path(os.environ.get("SKILLSMERGE_CANDIDATES", ""))
ROOTS = {
    "zeroclaw-registry": TOOL_DIR / "zeroclaw-skills",
    "hermes-oro": Path(os.environ.get("SKILLSMERGE_HERMES_ORO", Path.home() / ".hermes/profiles/oro/skills")),
    "hermes-default": Path(os.environ.get("SKILLSMERGE_HERMES_DEFAULT", Path.home() / ".hermes/skills")),
}
CAND = {"OC1": "code-reviewer", "OC2": "zeroclaw-simplify-review", "OC3": "auto-coder",
        "OC4": "git-assistant", "OC5": "web-researcher", "OC6": "doc-writer",
        "OC8": "discord-moderator", "OC9": "email-responder", "OC10": "data-analyst",
        "OC11": "sql-executor", "OC12": "knowledge-base", "OC13": "multi-agent-router",
        "OC14": "self-improving-agent", "OC15": "x-twitter-scraper"}


def main():
    if not CANDIDATES.is_dir():
        print("SKILLSMERGE_CANDIDATES must point at the bulk-merge candidate dir", file=sys.stderr)
        return 2
    cand_files = {f.name.split("-")[0]: f for f in CANDIDATES.glob("*candidate*.md")}
    results = []
    for cid, name in CAND.items():
        if cid not in cand_files:
            print(f"missing candidate file for {cid}", file=sys.stderr)
            return 2
        _, members = CLUSTERS[cid]
        srcs = [f for lib, rel in members for f in sorted((ROOTS[lib] / rel).rglob("*"))
                if f.is_file() and f.suffix in (".md", ".sh", ".py", ".js", ".ts")]
        d = BUNDLE / name
        combined = (d / "SKILL.md").read_text() + "\n" + "\n\n".join(
            rp.read_text() for rp in sorted((d / "references").rglob("*.md")))
        tmp = Path("/tmp/murmur-coverage-combined.md")
        tmp.write_text(combined)
        purity = coverage(tmp, srcs)["verbatim_pct"]
        have = {}
        for line in combined.splitlines():
            n = norm(line)
            if n:
                have[n] = have.get(n, 0) + 1
        need = missing = 0
        for line in cand_files[cid].read_text().splitlines():
            n = norm(line)
            if n:
                need += 1
                if have.get(n, 0) < 1:
                    missing += 1
                else:
                    have[n] -= 1
        results.append({"cluster": cid, "skill": name, "verbatim_purity_pct": purity,
                        "source_containment_pct": round((need - missing) / max(need, 1) * 100, 1),
                        "candidate_lines_lost": missing})
    ok = min(r["source_containment_pct"] for r in results) >= 99
    print(json.dumps({"verdict": "PASS" if ok else "FAIL", "results": results}, indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
