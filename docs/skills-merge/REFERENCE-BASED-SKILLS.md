# Doctrine: reference-based skills (token-cost optimization)

Owner directive (2026-12-09): skills are written **reference-based** — a lean
SKILL.md router plus deep `references/<topic>.md` files. Only the router enters
context on skill activation; the detail loads on demand via file reads. This
both cuts token cost and raises carried detail (references are not length-bound
the way an inline mega-skill is).

## Standard

1. **SKILL.md budget**: target ≤ 180 lines, hard cap 220 (git-assistant rides
   the cap at 204 with 140 references). Contents: frontmatter, provenance,
   title + scope, overview/router, core workflow/capabilities, unresolved-
   conflict section, the **Detailed references index** (one bullet per
   reference with a one-line hint).
2. **references/<topic>.md**: every other H2/H3 section of the merged body,
   verbatim, one file per topic, slug-deduped when headings repeat. Each file
   carries a one-line provenance header tying it back to the merged skill.
3. **Containment invariant**: SKILL.md + references combined must contain
   100% of the merged-candidate body lines (measured per skill, `norm`
   line-containment). Detail may move; nothing may vanish.
4. **Future merges** follow the same shape at creation time — candidates are
   split as part of assembly, not after.
5. **Carried skills** keep their original file trees (they were already
   reference-based where their sources were).

## Applied state (14 merged skills)

| Skill | Router lines | References | Activation reduction |
|---|---|---|---|
| code-reviewer | 74 | 33 | was 1056 |
| zeroclaw-simplify-review | 91 | 9 | was 368 |
| auto-coder | 73 | 22 | was 348 |
| git-assistant | 204 | 140 | was 4257 |
| web-researcher | 68 | 9 | was 1602 |
| doc-writer | 132 | 69 | was 1557 |
| discord-moderator | 169 | 124 | was 3550 |
| email-responder | 101 | 8 | was 351 |
| data-analyst | 94 | 30 | was 2473 |
| sql-executor | 40 | 5 | was 732 |
| knowledge-base | 103 | 51 | was 1647 |
| multi-agent-router | 141 | 101 | was 2065 |
| self-improving-agent | 65 | 15 | was 316 |
| x-twitter-scraper | 54 | 7 | was 589 |

Containment: 100.0% on all 14 (0 candidate lines lost). Splitter:
`docs/skills-merge/tools/` carries the transformation; duplicate-heading slug
collisions are deduped (`procedure.md`, `procedure-2.md`, …).
