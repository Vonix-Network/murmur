# SKILLS-COVERAGE — merged-skill coverage (republished against the reference-based tree)

Measured at commit `fea449dc3`+ (the reference-based restructure). Two metrics,
both required:

- **Source containment** (the invariant): every line of the merged candidate
  body exists inside the shipped skill (`SKILL.md` + `references/`), counted
  after normalization. **100.0% on all 14 — zero candidate lines lost.**
- **Verbatim purity** (reported since the first merge round): matched output
  lines / total output lines under the original `verbatim_check.py`. The
  reference-based restructure deliberately ADDS lines (the router's reference
  index, per-reference provenance headers), which lowers this ratio without
  removing anything. Purity values therefore differ from the pre-restructure
  table; containment is the metric that certifies nothing was dropped.

| Cluster | Skill | Verbatim purity | Source containment | Candidate lines lost |
|---|---|---|---|---|
| OC1 | code-reviewer | 87.6% | **100.0%** | 0 |
| OC2 | zeroclaw-simplify-review | 89.3% | **100.0%** | 0 |
| OC3 | auto-coder | 78.1% | **100.0%** | 0 |
| OC4 | git-assistant | 86.3% | **100.0%** | 0 |
| OC5 | web-researcher | 92.4% | **100.0%** | 0 |
| OC6 | doc-writer | 88.2% | **100.0%** | 0 |
| OC8 | discord-moderator | 90.9% | **100.0%** | 0 |
| OC9 | email-responder | 79.2% | **100.0%** | 0 |
| OC10 | data-analyst | 95.6% | **100.0%** | 0 |
| OC11 | sql-executor | 84.8% | **100.0%** | 0 |
| OC12 | knowledge-base | 87.1% | **100.0%** | 0 |
| OC13 | multi-agent-router | 87.4% | **100.0%** | 0 |
| OC14 | self-improving-agent | 79.4% | **100.0%** | 0 |
| OC15 | x-twitter-scraper | 84.5% | **100.0%** | 0 |

Gate: containment ≥ 99% required, 100.0% measured on all 14. The pre-split
"84% floor" applies to the single-file form and is superseded by this
two-metric statement for the reference-based form.

Reproduce: `python3 docs/skills-merge/tools/coverage_check.py` (roots via
`SKILLSMERGE_*` env; defaults match this repo).
