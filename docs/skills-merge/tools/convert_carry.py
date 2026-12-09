#!/usr/bin/env python3
"""Deterministic carry-over converter: canonical Hermes skill -> ZeroClaw bundle skill.

Verbatim rule: the body is copied byte-identical. Only the frontmatter is
normalised to the ZeroClaw Agent-Skills contract, and a provenance comment is
prepended under the frontmatter. Subdirectories (references/, scripts/, assets/,
siblings) are copied unchanged.
"""
import hashlib
import re
import shutil
import sys
from pathlib import Path

FM_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def split_frontmatter(text: str):
    m = FM_RE.match(text)
    if not m:
        return "", text
    return m.group(1), text[m.end():]


def parse_flat(fm_text: str) -> dict:
    """Minimal structured read: top-level keys; nested metadata.hermes.tags extracted."""
    out = {}
    lines = fm_text.splitlines()
    i = 0
    while i < len(lines):
        mk = re.match(r"^([A-Za-z_-]+):\s*(.*)$", lines[i])
        if not mk:
            i += 1
            continue
        key, val = mk.group(1), mk.group(2).strip()
        if key == "metadata":
            # walk nested block (indent >= 2) to find hermes.tags list
            j = i + 1
            block = []
            while j < len(lines) and (lines[j].startswith(" ") or lines[j].startswith("\t")):
                block.append(lines[j])
                j += 1
            in_hermes = False
            in_tags = False
            for bl in block:
                if re.match(r"^\s{2}hermes:", bl):
                    in_hermes = True
                    in_tags = False
                    continue
                if re.match(r"^\s{2}[A-Za-z_-]+:", bl):
                    in_hermes = False
                    in_tags = False
                if in_hermes and re.match(r"^\s{4}tags:", bl):
                    in_tags = True
                    continue
                if in_tags and re.match(r"^\s{6}-\s*", bl):
                    out.setdefault("tags", []).append(re.sub(r"^\s{6}-\s*", "", bl).strip())
            i = j
            continue
        if val in (">", ">-", "|", "|-"):
            buf = []
            j = i + 1
            while j < len(lines) and (lines[j].startswith(" ") or lines[j].startswith("\t")):
                buf.append(lines[j].strip())
                j += 1
            out[key] = " ".join(buf)
            i = j
            continue
        out[key] = val.strip().strip('"').strip("'")
        # flow-style list: tags: [a, b, c]
        v = out[key]
        if v.startswith("[") and v.endswith("]"):
            inner = v[1:-1].strip()
            out[key] = [s.strip().strip('"').strip("'") for s in inner.split(",") if s.strip()] if inner else []
        i += 1
    return out


def name_conforms(name: str) -> bool:
    return bool(re.fullmatch(r"[a-z0-9][a-z0-9-]*", name or ""))


def convert(src_dir: Path, library: str, rel: str, out_root: Path) -> dict:
    src_skill = src_dir / "SKILL.md"
    raw = src_skill.read_text()
    fm_text, body = split_frontmatter(raw)
    fm = parse_flat(fm_text)
    name = fm.get("name") or src_dir.name
    issues = []
    if not name_conforms(name):
        issues.append(f"name '{name}' does not conform to lowercase-hyphens; needs Luna decision")
    desc = fm.get("description", "")
    if not desc:
        issues.append("no description in source frontmatter")

    out_lines = ["---"]
    out_lines.append(f"name: {name}")
    out_lines.append(f"description: {desc}")
    if fm.get("license"):
        out_lines.append(f"license: {fm['license']}")
    if fm.get("author"):
        out_lines.append(f"author: {fm['author']}")
    if fm.get("version"):
        out_lines.append(f"version: {fm['version']}")
    category = rel.split("/")[0] if "/" in rel else "(root)"
    out_lines.append(f"category: {category}")
    if fm.get("tags"):
        out_lines.append("tags:")
        for t in fm["tags"]:
            out_lines.append(f"  - {t}")
    out_lines.append("---")
    out_lines.append("")
    sha = hashlib.sha256(src_skill.read_bytes()).hexdigest()
    dropped = [k for k in fm.keys() if k not in
               ("name", "description", "license", "author", "version", "tags")]
    prov = f"<!-- provenance: {library}:{rel} sha256:{sha[:16]}; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none"
    if dropped:
        prov += f"; dropped frontmatter keys: {', '.join(sorted(dropped))}"
    prov += " -->"
    out_lines.append(prov)

    out_dir = out_root / name
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "SKILL.md").write_text("\n".join(out_lines) + "\n" + body)

    # siblings/subdirs copied verbatim — but a sibling directory that is
    # itself a skill (contains SKILL.md at any depth) belongs to the library,
    # not to this skill; category-root skills (e.g. minecraft/SKILL.md with
    # sibling skill dirs) must not swallow their neighbours.
    for child in src_dir.iterdir():
        if child.name == "SKILL.md":
            continue
        if child.is_dir() and (child / "SKILL.md").exists():
            continue
        if child.is_dir():
            nested = list(child.rglob("SKILL.md"))
            if nested:
                # contains skill manifests below it — copy only non-skill leaves
                dest = out_dir / child.name
                dest.mkdir(parents=True, exist_ok=True)
                for sub in child.rglob("*"):
                    if sub.is_dir():
                        continue
                    rel = sub.relative_to(child)
                    if any(rel.is_relative_to(n.relative_to(child)) for n in nested if n.parent != child):
                        continue
                    (dest / rel).parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(sub, dest / rel)
                continue
        dest = out_dir / child.name
        if child.is_dir():
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(child, dest)
        else:
            shutil.copy2(child, dest)
    return {"name": name, "source": f"{library}:{rel}", "sha256": sha, "issues": issues}


def main():
    import csv
    rows = list(csv.DictReader(open("/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src/inventory.tsv"), delimiter="\t"))
    oro = [r for r in rows if r["library"] == "hermes-oro" and not r["rel_path"].startswith(".archive/")]
    default = [r for r in rows if r["library"] == "hermes-default" and not r["rel_path"].startswith(".archive/")]
    oro_names = set(r["name"] for r in oro)
    carry = [(r, "hermes-oro", Path("/home/vibegonex/.hermes/profiles/oro/skills")) for r in oro]
    carry += [(r, "hermes-default", Path("/home/vibegonex/.hermes/skills")) for r in default if r["name"] not in oro_names]
    # cluster members are excluded from plain carry — handled by the merge phase
    CLUSTER_MEMBERS = {
        # OC1 code-reviewer
        ("hermes-oro", "github/github-code-review"), ("hermes-oro", "software-development/requesting-code-review"),
        # OC2 zeroclaw-simplify-review
        ("hermes-default", "software-development/simplify-code"),
        # OC3 auto-coder
        ("hermes-oro", "autonomous-ai-agents/autonomous-coding-workflows"),
        # OC4 git-assistant (oro github wins its divergent pair)
        ("hermes-oro", "software-development/github"), ("hermes-oro", "github/github-repo-management"),
        ("hermes-oro", "github/github-pr-workflow"),
        # OC5 web-researcher
        ("hermes-oro", "research/grounded-citations"), ("hermes-oro", "research/parallel-cli"),
        # OC6 doc-writer
        ("hermes-oro", "software-development/project-documentation"), ("hermes-oro", "software-development/technical-documentation-writing"),
        # OC7 dropped by Luna: discord-community-support and public-support-bot-ops carry as-is
        # OC8 discord-moderator
        ("hermes-oro", "vonix/venary-discord-bot"),
        # OC9 email-responder
        ("hermes-oro", "email/email-inbox-triage"),
        # OC10 data-analyst (xlsx is a byte-identical pair; oro path used)
        ("hermes-oro", "productivity/xlsx"), ("hermes-oro", "data-science/jupyter-live-kernel"),
        # OC11 sql-executor
        ("hermes-oro", "devops/postgres-db-operations"),
        # OC12 knowledge-base
        ("hermes-default", "research/llm-wiki"), ("hermes-oro", "hermes/support-agent-knowledge-base-training"),
        # OC13 multi-agent-router
        ("hermes-oro", "autonomous-ai-agents/agent-delegation"), ("hermes-oro", "devops/kanban-orchestrator"),
        # OC14 self-improving-agent
        ("hermes-oro", "autonomous-ai-agents/self-maintaining-saas-agents"),
        # OC15 x-twitter-scraper
        ("hermes-oro", "social-media/xurl"),
    }
    results, skipped = [], []
    for r, lib, root in carry:
        rel_no_file = r["rel_path"].rsplit("/", 1)[0]
        if (lib, rel_no_file) in CLUSTER_MEMBERS:
            skipped.append((lib, rel_no_file))
            continue
        results.append(convert(root / rel_no_file, lib, rel_no_file, Path("/home/vibegonex/DEV/vonix-agent-team-final/skills/vonix-merged")))
    import json
    Path("/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src/carry-results.json").write_text(json.dumps(results, indent=2))
    print(f"converted: {len(results)}  skipped-for-clusters: {len(skipped)}  issues: {sum(1 for r in results if r['issues'])}")
    for r in results:
        if r["issues"]:
            print("ISSUE:", r["name"], r["issues"])


if __name__ == "__main__":
    main()
