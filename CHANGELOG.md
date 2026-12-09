# Changelog

All notable changes to **Murmur** are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Murmur covers **every agent in the flock** — changes that affect one agent are
listed under that agent; platform-wide changes are listed under the release.

## Agents covered by this changelog

| Agent | Role in the flock |
|---|---|
| **Commander** | The setup-first orchestrator Murmur ships: stands up agents for any agentic or coding task — configures providers and keys, assigns skill sets and tools, writes risk/runtime profiles, and manages the work through the Kanban control plane |
| **Example team** | A ready-to-clone starting flock in [`examples/vonix-agent-team/`](examples/vonix-agent-team/) — builder, worker, reviewer, researcher, and ops around a Commander |

---

## [Unreleased] — 1.0.0 in development

**The journey:** Murmur starts as a fork of the ZeroClaw runtime (v0.9.0,
MIT OR Apache-2.0). 1.0.0 is the destination — the **best-of-three engine
merge** (ZeroClaw kernel + Oh My Pi's edit engine and builtins + Hermes
doctrine — skills, evidence gates, dispatch — carrying the full Hermes-derived
skills library) plus the complete product surface. Nothing here is released
until the whole 1.0.0 state is ready and verified; this section tracks the
path from fork to final state.

The platform formerly built directly on the ZeroClaw runtime becomes the
**Murmur 1.0.0** package with its own identity, logo, Discord, skills library,
and changelog discipline.

### Added

- **Kanban engine** (`crates/zeroclaw-channels/kanban.rs`): boards, autonomous
  task claims, evidence-gated completion, and cross-profile check-off — a
  profile that completes work never verifies its own. Board read-modify-write
  mutations serialize across threads and processes; the first editable Discord
  board message uses a durable cross-process reservation; schema-version
  validation guards the board file with a bounded backup/recovery path.
- **Commander, the setup-first orchestrator**: one profile that stands up a
  whole team — it configures providers and keys, assigns skill bundles and
  tools, writes risk/runtime profiles, and provisions new agents for any
  agentic or coding task, all managed through the Kanban control plane. The
  orchestrator layer (`crates/zeroclaw-channels/orchestrator/mod.rs`) is its
  engine: bounded delegation packets, candidate pins, worker lifecycles, rescue
  and recovery, route-identity gates. A ready-to-clone example team ships in
  `examples/vonix-agent-team/` (builder, worker, reviewer, researcher, ops).
- **Task CLI** (`src/task_cli.rs`, `zeroclaw task` verb dispatch) with daemon
  hooks and the API channel surface (`crates/zeroclaw-api`). Discord handles
  reserved `/task` commands before enrichment; unquoted flags are handled
  explicitly.
- **Skills library: 357 skills** (`skills/murmur/`): 343 verbatim carries from
  the Hermes and ZeroClaw source trees + 14 merged expert skills, written
  reference-based (lean router + deep `references/`, 100.0% containment).
- **Personas and deployment example** (`examples/vonix-agent-team/`):
  builder, worker, reviewer, researcher, and ops around a Commander.
- **System test harness** (`tests/system/vonix_agent_team_harness.rs`).
- **Multi-language CLI strings** (en, es, fr, ja, zh-CN) for the new commands.
- **Murmur identity**: package name and logo (`assets/brand/murmur-logo.png`),
  `VERSION` markers, public Discord build, issue templates, fork notice.
- **Merge tooling and evidence** (`docs/skills-merge/`): inventory (538 → 381
  canonical), coverage and conflicts reports, ADR-0001, the reference-based
  skills doctrine, and the reproducible pipeline in `tools/`.
- Discord channel behavior updates (`zeroclaw-channels/discord`).
- (In progress) Commander's setup surface: agent provisioning with skill sets
  and tools via UI + CLI, provider & key management, guided setup
  (`zeroclaw init`), and the **Messages** wire protocol beside Chat
  Completions and Responses.

### Changed

- **Deployment home** `~/.zeroclaw-vonix` → `~/.murmur`; skill bundle path
  `skills/vonix-merged` → `skills/murmur`.
- **The Murmur Discord is the community server** — development status is
  public there.
- **Branch layout** simplified: `main` is the only release branch.

### Fixed

- Category-root skills no longer swallow sibling skills during conversion
  (23 category-root manifests handled; bundle verified flat).
- Flow-style YAML tags convert to proper list form.
- Broken markdown links that made the ZeroClaw loader fail closed were
  repaired (`research-paper-writing` relative targets; one example placeholder
  in `github-readme-documentation`), each documented in provenance.
- Reference-splitter slug collisions (duplicate headings across merged
  sources) now dedupe instead of overwriting.
- One real credential-like value found in a source skill was redacted and
  flagged per the secrets rule instead of being carried.

### Security

- Secrets scan across the whole bundle: 15 flags triaged — 1 real
  credential-like value redacted, the rest documented placeholders/sentinels.
  No credentials, tokens, or private data are carried into the library.
- Public Discord surfaces audited for private-infrastructure leakage; all
  private addresses scrubbed and verified by read-back.

[Unreleased]: https://github.com/Vonix-Network/murmur/compare/v0.9.0...main
