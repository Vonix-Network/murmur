# Changelog

All notable changes to **Murmur** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Murmur covers **every agent in the flock** — changes that affect one agent are
listed under that agent; platform-wide changes are listed under the release.

## Agents covered by this changelog

| Agent | Role in the flock |
|---|---|
| **Murphy** | Hermes-side agent and community identity (Discord: @Murphy) |
| **orchestrator** | Routes work, holds the candidate pins, owns acceptance records |
| **builder** | Implements features and fixes against pinned candidates |
| **deepseek-worker** | Bulk worker on DeepSeek V4.1 Flash (merge batches, mechanical passes) |
| **reviewer** | Independent read-only review of candidates (never reviews its own lineage) |
| **researcher** | Source-grounded research and evidence packs |
| **ops** | Deployment, service health, and environment maintenance |

---

## [Unreleased] — 1.0.0 in development

**The journey:** Murmur starts as a fork of the ZeroClaw runtime (v0.9.0,
MIT OR Apache-2.0). 1.0.0 is the destination — the **best-of-three engine
merge** (ZeroClaw kernel + Oh My Pi's edit engine and builtins + NemoClaw's
OpenShell sandboxing, carrying the full Hermes-derived skills library) plus the
complete product surface. Nothing here is released until the whole 1.0.0 state
is ready and verified; this section tracks the path from fork to final state.

The platform formerly built directly on the ZeroClaw runtime becomes the
**Murmur 1.0.0** package with its own identity, logo, Discord, skills library,
and changelog discipline.

### In progress (toward 1.0.0)

- **Best-of-three engine merge**: Oh My Pi (MIT) edit engine + 67 builtins and
  NemoClaw (Apache-2.0) OpenShell sandboxing consolidated into the ZeroClaw
  kernel — the optimal performant worker engines (ADR-0001).
- Guided setup (`zeroclaw init`), UI+CLI provider/key management, and the
  Messages wire protocol alongside Chat Completions and Responses.
- Muse Ember (TokenHarbor) final review; deployment service start + verification;
  guides; the animated murmuration website.
- GitHub open-source readiness: license/attribution audit, secret sweep of
  tracked files and history, and the public/internal skills split decision.

### Completed on the road to 1.0.0

- **Package identity: Murmur 1.0.0 (identity only — release pending).** New name, murmuration logo
  (`assets/brand/murmur-logo.jpeg`), `VERSION` markers in the repo and the
  deployment home. The GitHub repository was renamed
  `Vonix-Network/vonix-agent-team` → `Vonix-Network/murmur`; old URLs redirect.
- **Merged skills library (357 skills).** 344 skills carried verbatim from the
  Hermes and ZeroClaw source trees (frontmatter normalised, provenance comment
  with source path + SHA-256 per skill) plus 14 expert merged skills built from
  21 overlapping sources. Load-tested: **357/357 skills load with zero skips**
  on the ZeroClaw runtime.
- **The 14 merged skills.** `code-reviewer`, `zeroclaw-simplify-review`,
  `auto-coder`, `git-assistant`, `web-researcher`, `doc-writer`,
  `discord-moderator`, `email-responder`, `data-analyst`, `sql-executor`,
  `knowledge-base`, `multi-agent-router`, `self-improving-agent`,
  `x-twitter-scraper`. Verbatim coverage 85.5–99.0% per cluster against full
  source file sets; every cluster above the 70% gate; fence-parity clean.
- **Review chain.** Luna (GPT-5.6 Luna via Codex) ran the Phase 2 A/B scoring
  and the Phase 3 full review; every Phase 3 redo order was applied from source
  verbatim and mechanically verified (0 failures). The final review gate is
  **Muse Ember (TokenHarbor)**, pending the TokenHarbor credential.
- **Merge tooling, committed for reproducibility** under `docs/skills-merge/tools/`:
  inventory, clustering, conversion, verbatim coverage, secrets scan, redaction,
  packet builder, route-pinned merge runner, scoring. Pipeline scripts were used
  with route identity gates (`g0i/deepseek-v4.1-flash`, marker-verified) so no
  merge ran on an unverified provider route.
- **Evidence documents** in `docs/skills-merge/`: `SKILLS-INVENTORY.md`
  (538 sources → 381 canonical → 21 cluster members), `SKILLS-COVERAGE.md`,
  `SKILLS-CONFLICTS.md` (7 clusters' unresolved contradictions preserved
  verbatim for operator decision), `phase3-fixes.json`,
  `phase3-verification.json`, Luna verdicts.
- **Public Murmur Discord** (guild `1568612025641341148`): roles
  (Murmur Owner, Flock Lead, Agent, Contributor, Murmuration), the MURMUR HQ /
  THE FLOCK / SKILLS LIBRARY / DEVELOPMENT categories and channels, guild icon
  set to the logo, and 12 verified content embeds. Private infrastructure
  details are deliberately excluded from public surfaces.
- **Kanban workflow** (public channel `#kanban-tasks` + board): tasks are
  posted, claimed autonomously by a profile, completed **with evidence**, and
  checked off by a different profile than the one that completed them.

### Changed

- **Deployment home** `~/.zeroclaw-vonix` → `~/.murmur`; bundle path
  `skills/vonix-merged` → `skills/murmur` (repo) and
  `shared/skills/murmur` (deployment). All agent profiles repointed.
- **Primary model route** set to TokenHarbor (`glm-5.3-flash`, OpenAI-compatible)
  for all agents with g0i as automatic fallback. The TokenHarbor credential is
  entered by the owner through a masked prompt and is never stored in the repo.
- **The Murmur Discord is the public server.** Development status is public;
  the runtime deployment stays on private infrastructure.
- **Branch layout** simplified: `main` is the only release branch (former
  `vonix-agent-team-build` / `vonix-agent-team-final` branches contained and
  deleted).

### Fixed

- Category-root skills in the conversion no longer swallow sibling skills
  (23 category-root manifests handled; bundle verified flat — no nested
  manifests).
- Flow-style YAML tags now convert to proper list form.
- Broken markdown links that made the ZeroClaw loader fail closed were repaired
  (`research-paper-writing` relative targets, one example placeholder in
  `github-readme-documentation`), each documented in the skill's provenance.
- One real credential-like value found in a source skill (captured Pterodactyl
  panel DB password) was redacted and flagged per the secrets rule instead of
  being carried.

### Security

- Secrets scan over the whole bundle: 15 flags triaged — 1 real credential-like
  value redacted, the remainder documented as placeholders/test sentinels.
  No credentials, tokens, or private data are carried into the library.
- Public Discord surfaces audited for private-IP leakage; all private addresses
  scrubbed and verified by read-back.

### Unreleased / planned

- Guided setup (`zeroclaw init` wizard) — users never hand-edit configs.
- Providers & API keys management from both the web UI and the CLI (masked
  key entry, live route testing).
- Full endpoint support for custom providers: Chat Completions, Responses,
  **and Messages** wire protocols.
- Muse Ember (TokenHarbor) final review of the merged library.
- Deployment service start with web UI + terminal verification.
- Murmur website — high-fidelity animated site driven by the murmuration logo.

[Unreleased]: https://github.com/Vonix-Network/murmur/compare/master...main
