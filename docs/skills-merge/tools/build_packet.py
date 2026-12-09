#!/usr/bin/env python3
"""Build a merge packet for one cluster: brief + verbatim source files.

Writes: packet.md  (instructions + each source file in full, labeled)
"""
import csv
import json
import os
import sys
from pathlib import Path

SCRATCH = Path(os.environ.get("SKILLSMERGE_SCRATCH", Path(__file__).resolve().parent))

# cluster -> (output_name, [(library, rel_dir), ...])  — Luna-approved Phase 1 map
CLUSTERS = {
    "OC1": ("code-reviewer", [
        ("zeroclaw-registry", "skills/code-reviewer"),
        ("hermes-oro", "github/github-code-review"),
        ("hermes-oro", "software-development/requesting-code-review"),
    ]),
    "OC2": ("zeroclaw-simplify-review", [
        ("zeroclaw-registry", "skills/zeroclaw-simplify-review"),
        ("hermes-default", "software-development/simplify-code"),
    ]),
    "OC3": ("auto-coder", [
        ("zeroclaw-registry", "skills/auto-coder"),
        ("hermes-oro", "autonomous-ai-agents/autonomous-coding-workflows"),
    ]),
    "OC4": ("git-assistant", [
        ("zeroclaw-registry", "skills/git-assistant"),
        ("hermes-oro", "software-development/github"),
        ("hermes-oro", "github/github-repo-management"),
        ("hermes-oro", "github/github-pr-workflow"),
    ]),
    "OC5": ("web-researcher", [
        ("zeroclaw-registry", "skills/web-researcher"),
        ("hermes-oro", "research/grounded-citations"),
        ("hermes-oro", "research/parallel-cli"),
    ]),
    "OC6": ("doc-writer", [
        ("zeroclaw-registry", "skills/doc-writer"),
        ("hermes-oro", "software-development/project-documentation"),
        ("hermes-oro", "software-development/technical-documentation-writing"),
    ]),
    "OC8": ("discord-moderator", [
        ("zeroclaw-registry", "skills/discord-moderator"),
        ("hermes-oro", "vonix/venary-discord-bot"),
    ]),
    "OC9": ("email-responder", [
        ("zeroclaw-registry", "skills/email-responder"),
        ("zeroclaw-registry", "skills/inboxapi"),
        ("hermes-oro", "email/email-inbox-triage"),
    ]),
    "OC10": ("data-analyst", [
        ("zeroclaw-registry", "skills/data-analyst"),
        ("hermes-oro", "productivity/xlsx"),
        ("hermes-oro", "data-science/jupyter-live-kernel"),
    ]),
    "OC11": ("sql-executor", [
        ("zeroclaw-registry", "skills/sql-executor"),
        ("hermes-oro", "devops/postgres-db-operations"),
    ]),
    "OC12": ("knowledge-base", [
        ("zeroclaw-registry", "skills/knowledge-base"),
        ("hermes-default", "research/llm-wiki"),
        ("hermes-oro", "hermes/support-agent-knowledge-base-training"),
    ]),
    "OC13": ("multi-agent-router", [
        ("zeroclaw-registry", "skills/multi-agent-router"),
        ("hermes-oro", "autonomous-ai-agents/agent-delegation"),
        ("hermes-oro", "devops/kanban-orchestrator"),
    ]),
    "OC14": ("self-improving-agent", [
        ("zeroclaw-registry", "skills/self-improving-agent"),
        ("hermes-oro", "autonomous-ai-agents/self-maintaining-saas-agents"),
    ]),
    "OC15": ("x-twitter-scraper", [
        ("zeroclaw-registry", "skills/x-twitter-scraper"),
        ("hermes-oro", "social-media/xurl"),
    ]),
}

ROOTS = {
    "zeroclaw-registry": SCRATCH / "zeroclaw-skills",
    "hermes-oro": Path(os.environ.get("SKILLSMERGE_HERMES_ORO", Path.home() / ".hermes/profiles/oro/skills")),
    "hermes-default": Path(os.environ.get("SKILLSMERGE_HERMES_DEFAULT", Path.home() / ".hermes/skills")),
}

BRIEF = """You are the bulk merge worker for the SKILLS-MERGE BRIEF v0.1 (ZeroClaw agent skill library).

THE VERBATIM RULE (non-negotiable):
1. The source skills below are in your context in FULL. Copy; never paraphrase.
2. Sections that work are carried over VERBATIM. You may write ONLY:
   - the seams where sources are joined (one short transition sentence each),
   - genuinely new bridging/index text (e.g. a union description),
   - deletions of true duplicates (you MUST note each deletion in the provenance comment).
3. FORMAT: the output is a ZeroClaw Agent-Skills SKILL.md. Frontmatter contract:
   ---\\nname: <lowercase-hyphens>\\ndescription: <third person, covers the union>\\n[license: <SPDX if a source has one>]\\n[author: <original author if present>]\\nversion: 0.1.0\\ncategory: <category>\\n[tags:\\n  - <tag>]\\n---
   After the frontmatter, FIRST LINE of the body MUST be the provenance comment:
   <!-- provenance: merge of zeroclaw-registry:<name>[ + hermes-oro:<path>...]; seam: <which sections are new join text>; deletions: <what was deduplicated or none> -->
4. Body structure: keep each source's own heading hierarchy under the merge. Do not
   rewrite source headings or bullets. Union of coverage, dedup of repeats, conflicts
   NOT resolved silently: if two sources genuinely contradict on behaviour, keep BOTH
   passages verbatim inside a "## Source conflict (unresolved)" section and flag it.
5. Secrets: if any source contains a credential-like value (API key, token, password),
   do NOT copy it; replace with <REDACTED-FLAGGED> and note it in the provenance.
6. Output: EXACTLY ONE fenced ```markdown block containing the complete SKILL.md file,
   and nothing after it. No commentary outside the block.

OUTPUT SKILL NAME: {out_name}
SOURCE FILES (full content below):

{sources}
"""


def build(cluster: str) -> None:
    out_name, members = CLUSTERS[cluster]
    src_blocks = []
    for lib, rel in members:
        d = ROOTS[lib] / rel
        files = sorted(d.rglob("*"))
        for f in files:
            if f.is_file():
                text = f.read_text(errors="replace")
                lang = "markdown" if f.suffix in (".md", "") else ""
                src_blocks.append(f"### SOURCE FILE: {lib}:{f.relative_to(ROOTS[lib])} ({f.stat().st_size} bytes)\n```{lang}\n{text}\n```")
    packet = BRIEF.format(out_name=out_name, sources="\n\n".join(src_blocks))
    p = SCRATCH / f"packet-{cluster}.md"
    p.write_text(packet)
    print(f"packet-{cluster}.md: {len(packet)} chars, {len(members)} source dirs")


if __name__ == "__main__":
    for c in (sys.argv[1:] or list(CLUSTERS)):
        build(c)
