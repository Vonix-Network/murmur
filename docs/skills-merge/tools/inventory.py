#!/usr/bin/env python3
"""Phase 0 inventory: enumerate Hermes + ZeroClaw skill libraries completely.

Outputs (scratch):
  inventory.tsv      one row per source skill
  inventory-summary.json
"""
import json
import os
import re
import hashlib
from pathlib import Path

SCRATCH = Path("/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src")
HERMES_ROOTS = [
    ("hermes-default", Path("/home/vibegonex/.hermes/skills")),
    ("hermes-oro", Path("/home/vibegonex/.hermes/profiles/oro/skills")),
]
ZC_REGISTRY = SCRATCH / "zeroclaw-skills"
ZC_BUILTIN = Path(
    "/home/vibegonex/DEV/vonix-agent-team-final/crates/zeroclaw-runtime/src/skills/assets/zeroclaw-docs/SKILL.md"
)

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def parse_frontmatter(text: str) -> dict:
    m = FM_RE.match(text)
    if not m:
        return {}
    fm = {}
    key = None
    buf = []
    for line in m.group(1).splitlines():
        mk = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if mk:
            if key:
                fm[key] = " ".join(buf).strip()
            key = mk.group(1)
            rest = mk.group(2)
            if rest in (">", ">-", "|", "|-"):
                buf = []
            else:
                fm[key] = rest.strip().strip('"').strip("'")
                key = None
                buf = []
        elif key is not None:
            buf.append(line.strip())
    if key:
        fm[key] = " ".join(buf).strip()
    return fm


def walk(root: Path):
    for p in sorted(root.rglob("SKILL.md")):
        yield p


rows = []
for lib, root in HERMES_ROOTS:
    if not root.is_dir():
        continue
    for p in walk(root):
        rel = str(p.relative_to(root))
        try:
            text = p.read_text(errors="replace")
        except Exception:
            continue
        fm = parse_frontmatter(text)
        name = fm.get("name") or p.parent.name
        desc = re.sub(r"\s+", " ", fm.get("description", "")).strip()[:180]
        cat = rel.split("/")[0] if "/" in rel else "(root)"
        rows.append(
            {
                "library": lib,
                "name": name,
                "category": cat,
                "rel_path": rel,
                "abs_path": str(p),
                "bytes": p.stat().st_size,
                "sha256_12": hashlib.sha256(p.read_bytes()).hexdigest()[:12],
                "description": desc,
                "license": fm.get("license", ""),
                "version": fm.get("version", ""),
            }
        )

zc_rows = []
if ZC_REGISTRY.is_dir():
    for p in sorted(ZC_REGISTRY.rglob("SKILL.md")):
        text = p.read_text(errors="replace")
        fm = parse_frontmatter(text)
        name = fm.get("name") or p.parent.name
        desc = re.sub(r"\s+", " ", fm.get("description", "")).strip()[:180]
        cat = str(p.relative_to(ZC_REGISTRY)).split("/")[1] if len(p.relative_to(ZC_REGISTRY).parts) > 2 else "(root)"
        rows.append(
            {
                "library": "zeroclaw-registry",
                "name": name,
                "category": cat,
                "rel_path": str(p.relative_to(ZC_REGISTRY)),
                "abs_path": str(p),
                "bytes": p.stat().st_size,
                "sha256_12": hashlib.sha256(p.read_bytes()).hexdigest()[:12],
                "description": desc,
                "license": fm.get("license", ""),
                "version": fm.get("version", ""),
            }
        )
if ZC_BUILTIN.is_file():
    text = ZC_BUILTIN.read_text(errors="replace")
    fm = parse_frontmatter(text)
    rows.append(
        {
            "library": "zeroclaw-builtin",
            "name": fm.get("name", "zeroclaw-docs"),
            "category": "(embedded)",
            "rel_path": "assets/zeroclaw-docs/SKILL.md",
            "abs_path": str(ZC_BUILTIN),
            "bytes": ZC_BUILTIN.stat().st_size,
            "sha256_12": hashlib.sha256(ZC_BUILTIN.read_bytes()).hexdigest()[:12],
            "description": re.sub(r"\s+", " ", fm.get("description", "")).strip()[:180],
            "license": fm.get("license", ""),
            "version": fm.get("version", ""),
        }
    )

# name-level overlap detection across libraries
by_name = {}
for r in rows:
    by_name.setdefault(r["name"].lower(), []).append(r["library"])
overlaps = {n: libs for n, libs in by_name.items() if len(set(libs)) > 1}

# ZeroClaw x Hermes topic overlap candidates: keyword map
ZC_NAMES = [r["name"] for r in rows if r["library"].startswith("zeroclaw")]
KEYWORDS = {
    "api-tester": ["api", "test", "http", "endpoint"],
    "auto-coder": ["coding", "code", "build", "delegate", "worker", "agent-team", "autonomous"],
    "code-reviewer": ["review", "code-review", "audit"],
    "data-analyst": ["data", "analys", "xlsx", "csv", "jupyter", "spreadsheet"],
    "discord-community-support": ["discord", "support", "bot"],
    "discord-moderator": ["discord", "moderat", "management"],
    "doc-writer": ["doc", "readme", "changelog", "documentation"],
    "email-responder": ["email", "inbox", "mail", "triage"],
    "git-assistant": ["git", "github", "repo", "branch", "pr"],
    "inboxapi": ["inbox", "email", "mail"],
    "knowledge-base": ["knowledge", "wiki", "kb", "corpus"],
    "multi-agent-router": ["agent", "orchestr", "delegat", "route", "dispatch"],
    "self-improving-agent": ["self-", "improve", "saas", "loop"],
    "slack-connector": ["slack"],
    "sql-executor": ["sql", "postgres", "database", "sqlite"],
    "telegram-assistant": ["telegram"],
    "web-researcher": ["research", "web", "search", "citation", "monitor"],
    "x-twitter-scraper": ["x/", "twitter", "xurl", "social"],
    "zeroclaw-simplify-review": ["slop", "simplify", "comment", "deslop"],
    "zeroclaw-docs": ["hermes-agent", "runtime", "cli", "zeroclaw"],
}
topic_overlap = {}
for r in rows:
    if not r["library"].startswith("zeroclaw"):
        continue
    hay = (r["name"] + " " + r["description"]).lower()
    hits = []
    for n, r2 in ((x["name"], x) for x in rows if x["library"].startswith("hermes")):
        h2 = (n + " " + x["description"] if False else n + " " + r2["description"]).lower()
        kw = KEYWORDS.get(r["name"], [])
        if any(k in h2 for k in kw if len(k) > 3):
            hits.append(n)
    topic_overlap[r["name"]] = sorted(set(hits))

# exact-path duplicates between the two Hermes roots
hermes_paths = {}
for r in rows:
    if r["library"].startswith("hermes"):
        hermes_paths.setdefault(r["rel_path"], []).append(r["library"])
dup_paths = {p: libs for p, libs in hermes_paths.items() if len(libs) > 1}

out = {
    "total": len(rows),
    "by_library": {},
    "exact_name_overlaps": overlaps,
    "exact_path_duplicates_between_hermes_roots": dup_paths,
    "topic_overlap_candidates": topic_overlap,
}
for r in rows:
    out["by_library"].setdefault(r["library"], 0)
    out["by_library"][r["library"]] += 1

with open(SCRATCH / "inventory.json", "w") as f:
    json.dump(out, f, indent=2)
with open(SCRATCH / "inventory.tsv", "w") as f:
    f.write("library\tname\tcategory\trel_path\tbytes\tsha256_12\tlicense\tversion\tdescription\n")
    for r in rows:
        f.write(
            "\t".join(
                [
                    r["library"],
                    r["name"],
                    r["category"],
                    r["rel_path"],
                    str(r["bytes"]),
                    r["sha256_12"],
                    r["license"],
                    r["version"],
                    r["description"].replace("\t", " "),
                ]
            )
            + "\n"
        )

print(json.dumps(out["by_library"], indent=2))
print("TOTAL:", len(rows))
print("EXACT NAME OVERLAPS:", json.dumps(overlaps))
print("PATH DUPS BETWEEN HERMES ROOTS:", len(dup_paths))
print("TOPIC OVERLAP CANDIDATES:")
for k, v in topic_overlap.items():
    print(f"  {k}: {len(v)} candidates")
