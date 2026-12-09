#!/usr/bin/env python3
"""WP-R: restructure the 14 merged skills into reference-based form.

Doctrine (owner directive): skills are written REFERENCE-BASED — a lean SKILL.md
router (frontmatter, provenance, overview, workflow, reference index) plus deep
references/<topic>.md files. Token-cost optimization: only the router enters
context on activation; detail loads on demand. Coverage is preserved: every
source line still exists inside the skill (SKILL.md + references combined).

Split rules:
- Keep in SKILL.md: frontmatter, provenance comment, H1 title, "Merge scope"
  / overview / "Workflow" / "Core Capabilities" / router tables, "Source
  conflict (unresolved)", "Example usage" if small (<=15 lines).
- Move to references/: every other H2/H3 section, one file per top-level
  topic, slugified; long "Workflow" subsections stay in SKILL.md only if the
  whole SKILL.md stays under the budget.
- Budget: SKILL.md target <= 180 lines (hard cap 220). If the router content
  alone exceeds the cap, the largest non-essential H2 sections are demoted to
  references until it fits.
- Every reference file gets a one-line provenance header linking back.
- SKILL.md gains a "## Detailed references" index (bullet list with one-line
  descriptions) so the agent knows what to load when.

Idempotent: running twice on an already-split skill is a no-op (marker check).
"""
import json, os, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_packet import CLUSTERS
from verbatim_check import coverage

ROOTS = {"zeroclaw-registry": Path("zeroclaw-skills"),
         "hermes-oro": Path(os.environ.get("SKILLSMERGE_HERMES_ORO", Path.home() / ".hermes/profiles/oro/skills")),
         "hermes-default": Path(os.environ.get("SKILLSMERGE_HERMES_DEFAULT", Path.home() / ".hermes/skills"))}
CAND = {"OC1": "code-reviewer", "OC2": "zeroclaw-simplify-review", "OC3": "auto-coder",
        "OC4": "git-assistant", "OC5": "web-researcher", "OC6": "doc-writer",
        "OC8": "discord-moderator", "OC9": "email-responder", "OC10": "data-analyst",
        "OC11": "sql-executor", "OC12": "knowledge-base", "OC13": "multi-agent-router",
        "OC14": "self-improving-agent", "OC15": "x-twitter-scraper"}
BUNDLE = Path("/home/vibegonex/DEV/vonix-agent-team-final/skills/murmur")
KEEP_HEADINGS = {"merge scope", "core capabilities", "workflow", "source conflict (unresolved)",
                 "example usage", "router", "research scope", "zeroclaw preflight scope"}
BUDGET = 220


def slugify(h):
    s = re.sub(r"[^a-z0-9 ]", "", h.lower()).strip().replace(" ", "-")
    return s or "section"


def split_skill(text):
    lines = text.splitlines()
    # locate frontmatter end and provenance
    fm_end = 0
    if lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                fm_end = i + 1
                break
    # body after frontmatter; provenance comment is a <!-- ... --> block
    body_start = fm_end
    m = re.match(r"\s*<!-- provenance:", "\n".join(lines[body_start:body_start+1]))
    prov_lines = []
    if m:
        j = body_start
        while j < len(lines) and not lines[j].rstrip().endswith("-->"):
            prov_lines.append(lines[j]); j += 1
        prov_lines.append(lines[j])
        body_start = j + 1
    # section the rest by H2
    body = lines[body_start:]
    sections = []  # (heading, [lines])
    cur_h, cur = None, []
    for ln in body:
        if re.match(r"^## ", ln):
            if cur_h is not None:
                sections.append((cur_h, cur))
            cur_h, cur = ln[3:].strip(), [ln]
        else:
            if cur_h is None:
                cur_h = "(preamble)"
            cur.append(ln)
    if cur_h is not None:
        sections.append((cur_h, cur))
    return lines[:fm_end], prov_lines, sections


def main():
    report = []
    for cid, name in CAND.items():
        d = BUNDLE / name
        sk = d / "SKILL.md"
        t = sk.read_text()
        if "## Detailed references" in t:
            report.append({"cluster": cid, "skill": name, "state": "already reference-based"})
            continue
        fm, prov, sections = split_skill(t)
        keep, move = [], []
        for h, lines in sections:
            (keep if h == "(preamble)" or h.lower() in KEEP_HEADINGS else move).append((h, lines))
        router = []
        router += fm
        router += prov
        router.append("")
        for h, lines in keep:
            router += lines
            router.append("")
        # demote largest keep-sections if over budget
        def rlen(rs):
            return len("\n".join(rs).splitlines())
        while rlen(router) > BUDGET and keep:
            # demote the largest non-essential kept section
            cand = [i for i, (h, _) in enumerate(keep) if h not in ("(preamble)",)
                    and h.lower() not in {"source conflict (unresolved)", "merge scope"}]
            if not cand:
                break
            i = max(cand, key=lambda i: len(keep[i][1]))
            move.insert(0, keep.pop(i))
            router = []
            router += fm; router += prov; router.append("")
            for h, lines in keep:
                router += lines; router.append("")
        # reference index
        refs = []
        used = {}
        for h, lines in move:
            slug = slugify(h)
            used[slug] = used.get(slug, 0) + 1
            if used[slug] > 1:
                slug = f"{slug}-{used[slug]}"
            rp = d / "references" / f"{slug}.md"
            rp.parent.mkdir(exist_ok=True)
            body = "\n".join(lines).strip() + "\n"
            rp.write_text(f"<!-- part of the murmur merged skill '{name}' (cluster {cid}); "
                          f"extracted verbatim from the merged body for on-demand loading -->\n\n" + body)
            first = next((ln.strip("#*- ") for ln in lines[1:4] if ln.strip() and not ln.startswith("##")), h)
            refs.append((h, f"references/{slug}.md", first[:100]))
        router.append("## Detailed references")
        router.append("")
        router.append("Load these on demand (file reads) — they carry the section detail:")
        router.append("")
        for h, path, hint in refs:
            router.append(f"- `{path}` — {h}: {hint}")
        router.append("")
        sk.write_text("\n".join(router).rstrip() + "\n")
        report.append({"cluster": cid, "skill": name, "router_lines": rlen(router),
                       "references": len(refs), "moved_sections": [h for h, _ in move]})
    print(json.dumps(report, indent=1))
    Path("/home/vibegonex/.hermes/profiles/oro/cache/scratch/wp-r-report.json").write_text(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
