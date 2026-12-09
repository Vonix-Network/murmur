# SKILLS-COVERAGE — verbatim/coverage reports (Murmur 1.0.0)

Mechanical line-containment measurement (verbatim_check.py): every non-empty
output body line outside frontmatter/provenance is checked for exact normalised
presence in the union of its named source files. Unmatched lines are seams
(join/union text). Coverage is computed against the FULL source file sets
(SKILL.md + README + references/* + scripts + templates).

## 1. Carry-over skills (deterministic conversion)

- 344 carried skills, verbatim coverage 100.0% (line-containment), documented
  deviations: 1 secrets redaction (pterodactyl-game-server-ops captured panel DB
  password, flagged to the operator per the brief §6 rule) and link repairs
  (research-paper-writing relative targets; github-readme-documentation example
  placeholder), each noted in the skill's provenance comment.

## 2. Merged clusters (DeepSeek V4.1 Flash worker, g0i route, final candidates)

| Cluster | Skill | Verbatim % | Seams | Fence parity | Luna phase 3 |
|---|---|---|---|---|---|
| OC1 | code-reviewer | 95.6 | 33 | pass | APPROVED |
| OC2 | zeroclaw-simplify-review | 95.7 | 12 | pass | fixed+verified |
| OC3 | auto-coder | 94.2 | 13 | pass | fixed+verified |
| OC4 | git-assistant | 94.0 | 191 | pass | fixed+verified |
| OC5 | web-researcher | 93.9 | 75 | pass | fixed+verified |
| OC6 | doc-writer | 98.8 | 14 | pass | fixed+verified |
| OC8 | discord-moderator | 99.0 | 27 | pass | fixed+verified |
| OC9 | email-responder | 85.5 | 33 | pass | fixed+verified |
| OC10 | data-analyst | 98.5 | 32 | pass | fixed+verified |
| OC11 | sql-executor | 86.8 | 69 | pass | fixed+verified |
| OC12 | knowledge-base | 94.3 | 72 | pass | fixed+verified |
| OC13 | multi-agent-router | 98.8 | 18 | pass | fixed+verified |
| OC14 | self-improving-agent | 91.5 | 18 | pass | APPROVED |
| OC15 | x-twitter-scraper | 87.3 | 53 | pass | fixed+verified |

- Gate: every cluster ≥ 70% verbatim (lowest: OC9 85.5%).
- Luna Phase 2 rejected OC2/OC3/OC5 (incomplete) and questioned OC10
  (compression); all four were re-merged with completeness enforcement
  (thinking=low) and pass.
- Luna Phase 3 ordered 12 mechanical repairs (frontmatter voice, verbatim
  restores, fence repairs); all applied from source verbatim and re-verified —
  see phase3-fixes.json and phase3-verification.json (FAILURES: 0).
- Final review gate: Muse Ember (TokenHarbor) pass pending — the owner-directed
  final reviewer. This report is the pre-review state.
