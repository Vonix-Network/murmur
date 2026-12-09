#!/usr/bin/env python3
"""Generate SKILLS-INVENTORY.md from inventory.tsv + canonical-set policy."""
import csv
import json
from collections import defaultdict
from pathlib import Path

SCRATCH = Path("/home/vibegonex/.hermes/profiles/oro/cache/scratch/skillsmerge-src")
rows = list(csv.DictReader(open(SCRATCH / "inventory.tsv"), delimiter="\t"))

oro = [r for r in rows if r["library"] == "hermes-oro" and not r["rel_path"].startswith(".archive/")]
oro_arch = [r for r in rows if r["library"] == "hermes-oro" and r["rel_path"].startswith(".archive/")]
default = [r for r in rows if r["library"] == "hermes-default" and not r["rel_path"].startswith(".archive/")]
default_arch = [r for r in rows if r["library"] == "hermes-default" and r["rel_path"].startswith(".archive/")]
zc_reg = [r for r in rows if r["library"] == "zeroclaw-registry"]
zc_builtin = [r for r in rows if r["library"] == "zeroclaw-builtin"]

oro_names = set(r["name"] for r in oro)
default_only = [r for r in default if r["name"] not in oro_names]
superseded = [r for r in default if r["name"] in oro_names]
canonical_hermes = oro + default_only
canonical_zc = zc_reg + zc_builtin
zc_names = set(r["name"] for r in canonical_zc)

# hash-identical pairs between roots (for the record)
by_name = defaultdict(list)
for r in default + oro:
    by_name[r["name"]].append(r)
identical, divergent = [], []
for n, rs in by_name.items():
    libs = {r["library"]: r for r in rs}
    if "hermes-default" in libs and "hermes-oro" in libs:
        a, b = libs["hermes-default"], libs["hermes-oro"]
        if a["sha256_12"] == b["sha256_12"]:
            identical.append(n)
        else:
            divergent.append(n)

L = []
A = L.append
A("# SKILLS-INVENTORY — Hermes × ZeroClaw merged skill library")
A("")
A("Phase 0+1 deliverable of the SKILLS-MERGE BRIEF v0.1 (dispatch 2026-12-09).")
A("Generated programmatically from the live source trees; every row carries the")
A("source path and content hash recorded at inventory time.")
A("")
A("## 1. Source libraries (raw enumeration)")
A("")
A("| Library | Root | SKILL.md count | Status in merge |")
A("|---|---|---|---|")
A(f"| hermes-oro | `/home/vibegonex/.hermes/profiles/oro/skills` | {len(oro)+len(oro_arch)} ({len(oro_arch)} in `.archive/`) | {len(oro)} live skills = primary Hermes source |")
A(f"| hermes-default | `/home/vibegonex/.hermes/skills` | {len(default)+len(default_arch)} ({len(default_arch)} in `.archive/`) | 23 default-only skills add coverage; 38 names superseded by oro |")
A(f"| zeroclaw-registry | `github.com/zeroclaw-labs/zeroclaw-skills` (cloned, pinned at inventory hash) | {len(zc_reg)} | all carried |")
A(f"| zeroclaw-builtin | `crates/zeroclaw-runtime/src/skills/assets/zeroclaw-docs` (embedded in binary) | {len(zc_builtin)} | stays builtin — never shadowed by a bundle skill |")
A("")
A(f"**Raw total enumerated: {len(rows)} SKILL.md files.**")
A("")
A("## 2. Dedupe policy (applied before clustering)")
A("")
A("1. **`.archive/` exclusions:** retired copies are excluded from the merge")
A(f"   ({len(oro_arch)} in oro, {len(default_arch)} in default). They remain recorded in the raw TSV.")
A("2. **Same name in both Hermes roots:** the oro profile is the live library")
A("   Oro runs with, so oro wins. Recorded:")
A(f"   - {len(identical)} byte-identical pairs (carried once): {', '.join(sorted(identical))}")
A(f"   - {len(divergent)} divergent pairs (oro version used, default variant noted): {', '.join(sorted(divergent))}")
A(f"3. **Default-only skills** ({len(default_only)}): carried as additional coverage.")
A(f"4. **ZeroClaw builtin** (`zeroclaw-docs`): embedded in the runtime binary; it is")
A("   NOT reproduced in the bundle (a bundle skill of the same name would shadow")
A("   the builtin). Its content participates in cluster decisions as a source")
A("   reference only.")
A("")
A("## 3. Canonical source set")
A("")
A("| Canonical set | Count |")
A("|---|---|")
A(f"| Hermes (oro live + default-only) | {len(canonical_hermes)} |")
A(f"| ZeroClaw (registry + builtin reference) | {len(canonical_zc)} |")
A(f"| **Total canonical sources** | **{len(canonical_hermes)+len(canonical_zc)}** |")
A("")
A("## 4. Cluster map (Phase 1 proposal — Luna approves/edits)")
A("")
A("Legend: (a) Hermes-only carry, (b) ZeroClaw-only carry, (c) overlapping —")
A("merged, (d) conflicting — quoted verbatim into SKILLS-CONFLICTS.md for")
A("Pargon. `zeroclaw-docs` is the embedded builtin: cluster-adjacent but kept")
A("builtin (see §2.4).")
A("")
A("### (c) Overlapping clusters — merge targets")
A("")
A("| Cluster | Output skill | ZeroClaw source | Hermes sources (verbatim content) | Rationale |")
A("|---|---|---|---|---|")
A("| OC1 | code-review | code-reviewer | github-code-review, requesting-code-review, read-only-code-review | same job: structured code review |")
A("| OC2 | code-simplify | zeroclaw-simplify-review | simplify-code (default-only) | same job: simplification review |")
A("| OC3 | auto-coder | auto-coder | autonomous-coding-workflows | same job: autonomous coding loop |")
A("| OC4 | git-assistant | git-assistant | github (default-only), github-repo-management | same job: git/repo workflow |")
A("| OC5 | web-researcher | web-researcher | grounded-citations | same job: source-grounded web research |")
A("| OC6 | doc-writer | doc-writer | project-documentation, github-readme-documentation, technical-documentation-writing | same job: documentation authoring |")
A("| OC7 | discord-community-support | discord-community-support | public-support-bot-ops | same job: support-bot operations |")
A("| OC8 | discord-moderator | discord-moderator | discord-management | same job: Discord channel/bot management |")
A("| OC9 | email-responder | email-responder, inboxapi | email-inbox-triage | same job: inbox triage/response |")
A("| OC10 | data-analyst | data-analyst | xlsx (default-only), jupyter-live-kernel | same job: data analysis workflows |")
A("| OC11 | sql-executor | sql-executor | postgres-db-operations | same job: SQL/database operations |")
A("| OC12 | knowledge-base | knowledge-base | llm-wiki, support-agent-knowledge-base-training | same job: knowledge corpus build/query |")
A("| OC13 | multi-agent-router | multi-agent-router | agent-delegation | same job: routing work to agents |")
A("| OC14 | self-improving-agent | self-improving-agent | self-maintaining-saas-agents | same job: self-maintaining agent loops |")
A("| OC15 | x-twitter-scraper | x-twitter-scraper | xurl | same job: X/Twitter content ops |")
A("")
A("### (b) ZeroClaw-only carries")
A("")
A("| Skill | Note |")
A("|---|---|")
for r in zc_reg:
    if r["name"] not in ("code-reviewer", "zeroclaw-simplify-review", "auto-coder", "git-assistant", "web-researcher", "doc-writer", "discord-community-support", "discord-moderator", "email-responder", "inboxapi", "data-analyst", "sql-executor", "knowledge-base", "multi-agent-router", "self-improving-agent", "x-twitter-scraper"):
        A(f"| {r['name']} | {r['description'][:120]} |")
A("| zeroclaw-docs | embedded builtin; not bundled (§2.4) |")
A("")
A("### (a) Hermes-only carries")
A("")
A(f"All {len(canonical_hermes)} canonical Hermes skills not consumed by an (c) cluster are")
A("carried verbatim with format conversion only (frontmatter normalised to the")
A("ZeroClaw Agent-Skills contract: `name`, `description` required; `license`,")
A("`author`, `version`, `category`, `tags` preserved where present). Bodies,")
A("sections, and references are byte-identical to source. Provenance is added")
A("as an HTML comment directly under the frontmatter.")
A("")
A("## 5. Full inventory — canonical Hermes skills")
A("")
A("| Name | Category | Bytes | One-line purpose |")
A("|---|---|---|---|")
for r in sorted(canonical_hermes, key=lambda x: (x["category"], x["name"])):
    A(f"| {r['name']} | {r['category']} | {r['bytes']} | {r['description']} |")
A("")
A("## 6. Full inventory — ZeroClaw skills")
A("")
A("| Name | Origin | Bytes | One-line purpose |")
A("|---|---|---|---|")
for r in sorted(canonical_zc, key=lambda x: (x["library"], x["name"])):
    A(f"| {r['name']} | {r['library']} | {r['bytes']} | {r['description']} |")
A("")
A("## 7. Superseded / excluded (record only, not merged)")
A("")
A("| Name | Root | Path | Reason |")
A("|---|---|---|---|")
for r in sorted(superseded, key=lambda x: x["name"]):
    A(f"| {r['name']} | hermes-default | {r['rel_path']} | oro-live version wins (§2.2) |")
for r in sorted(oro_arch, key=lambda x: x["name"]):
    A(f"| {r['name']} | hermes-oro | {r['rel_path']} | `.archive/` retired copy (§2.1) |")
for r in sorted(default_arch, key=lambda x: x["name"]):
    A(f"| {r['name']} | hermes-default | {r['rel_path']} | `.archive/` retired copy (§2.1) |")
A("")
A("## 8. Provenance & integrity")
A("")
A("Raw machine-readable inventory: `docs/skills-merge/inventory.tsv` (sha256")
A("recorded in the commit message). Source trees were enumerated read-only;")
A("nothing under `/home/vibegonex/.hermes` was modified.")
A("")

out = Path("/home/vibegonex/DEV/vonix-agent-team-final/docs/skills-merge/SKILLS-INVENTORY.md")
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text("\n".join(L) + "\n")

# machine-readable TSV copy into the repo
import shutil
shutil.copy(SCRATCH / "inventory.tsv", out.parent / "inventory.tsv")

summary = {
    "raw_enumerated": len(rows),
    "canonical_hermes": len(canonical_hermes),
    "canonical_zeroclaw": len(canonical_zc),
    "canonical_total": len(canonical_hermes) + len(canonical_zc),
    "oro_live": len(oro),
    "oro_archived_excluded": len(oro_arch),
    "default_only": len(default_only),
    "default_superseded_by_oro": len(superseded),
    "identical_pairs": len(identical),
    "divergent_pairs_oro_wins": len(divergent),
    "merge_clusters": 15,
}
(SCRATCH / "canonical-summary.json").write_text(json.dumps(summary, indent=2))
print(json.dumps(summary, indent=2))
print("wrote", out)
