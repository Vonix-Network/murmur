# Vonix Agent Team build plan

**Ticket:** `WPK-2026-12-07-v0.6-omp-successor`
**Status:** WPK implementation candidate gated locally; successor review not performed
**Date:** 2026-12-07
**Candidate root:** `/home/vibegonex/DEV/vonix-agent-team`
**Candidate branch:** `vonix-agent-team-build`
**Pinned base:** `c508fee52b218ee1727189d03ceaf85a6cdf5afb` / tree `9f7f1d6674fe7a809827313e50134363387c7073`
**Origin:** `https://github.com/Vonix-Network/vonix-agent-team.git` (no push performed)

This is a local private implementation candidate. No credentials, portal
actions, GitHub actions, VPS work, live Discord actions, deployment, or
publication are performed by this package.

## Decisions and live baseline

- Work stays on Oro's box for this package.
- The private Vonix origin remote is present locally; this run does not use it
  for a push. The existing `upstream` remote is preserved.
- This candidate starts exactly from the immutable WPK pin above, not from a
  floating branch or tag.
- Build locally first. Defer private GitHub-fork creation and Discord bot
  creation/live proof until the required portal/account authority is separately
  authorized and available.
- ZeroClaw provides Discord aliases, named agents, provider configuration and
  routing, memory, skills, cron, MCP, approvals, and a native agent loop.
  Vonix work extends and composes these existing surfaces. Runtime state uses
  the canonical data directory: mode bindings remain in their existing file,
  and the WPK board is stored in `<data-dir>/vonix/kanban.json`.
- The current Codex marker succeeded for a non-interactive write run:
  requested model `gpt-5.6-luna`; observed live marker route
  `gpt-5.6-luna` through provider `openai`; sandbox `workspace-write`.
- The Grok CLI is installed and its live/default model is `grok-4.6` (the local
  binary reports `grok 1.0.92`). OMP is installed (`omp/19.2.1`) and the
  observed model inventory includes `deepseek-ai/deepseek-v4.1-flash-1017`.
  A fresh OMP inventory read was `BLOCKED` by its read-only local database;
  this plan does not treat that failed recheck as proof of a different state.

## Review rule

**Luna-builder/Sol-only-final-review:** Luna is the builder; Sol performs the
only final review. No intermediate review gates are introduced.

Codex route wording from the owner is retained exactly: **Codex CLI
non-interactive write run, requested model gpt-5.6-luna, observed live marker
route gpt-5.6-luna through provider openai, sandbox workspace-write.**

## Work packages and acceptance criteria

### WP0 — pinned local foundation

- Keep the candidate on Oro's box and preserve the `upstream` remote.
- Record the repository HEAD, the `v0.9.0` tag/commit, the route facts, and
  the authority boundary in the evidence ledger.
- Use `6c78ba59bce6a3d5079cf0c0310488770e264ad4` as the initial fork base;
  never silently substitute floating upstream `HEAD`.
- Acceptance: a local worker can reproduce the baseline and identify every
  unavailable external proof as `BLOCKED`; no secret or external mutation is
  required.

### WP1 — named-agent team topology

- Define Vonix roles as named `[agents.<alias>]` entries and wire each role to
  existing provider, runtime/risk, channel, workspace, memory, skill, MCP,
  and cron references.
- Keep the canonical source in ZeroClaw configuration and its existing
  resolver/runtime paths. Do not add a second registry or long-lived policy
  snapshot.
- Acceptance: each role has an explicit owner, model/provider route,
  workspace and trust boundary; agent references validate; existing agents
  remain additive and unaffected.

### WP2 — Discord channel alias and proof

- Extend the existing Discord alias surface with the smallest Vonix routing
  configuration needed for the team, including least-privilege guild/channel
  and sender scope where applicable.
- Keep bot tokens out of Markdown, config examples, logs, and commits; use
  the repository's secret-config path when authorized.
- Acceptance: local configuration/schema checks pass. Discord bot creation,
  portal intents, invitation, and a live inbound/reply proof remain
  `BLOCKED` until Discord Developer Portal and account authority are
  available; local inspection cannot prove them.

### WP3 — provider and model routes

- Reuse provider profiles and model routes for the team. Keep the Codex route
  fact above, Grok's `grok-4.6` default, and OMP's observed
  `deepseek-ai/deepseek-v4.1-flash-1017` inventory as environment inputs,
  not duplicated config state.
- Define fallback and attribution behavior through the existing routing
  lifecycle; do not hard-code credentials or vendor state into agent records.
- Acceptance: every selected route resolves to an existing provider/profile,
  requested-versus-served model attribution is observable, and unavailable
  provider authentication or live calls are recorded as `BLOCKED` rather than
  guessed.

### WP4 — capabilities, safety, and operations

- Extend existing memory, skills, cron, MCP, approval, and native agent-loop
  behavior. Scope bundles and tools per agent; preserve approval gates,
  workspace boundaries, auditability, cancellation, and fail-closed behavior.
- Use cron ownership and runtime policy already defined by ZeroClaw. MCP
  servers are not exposed merely because they exist; an agent must receive
  the relevant bundle and normal approval policy still applies.
- Acceptance: each capability has an owning config/runtime source, a named
  least-privilege boundary, and a local validation path. No approval bypass,
  unrestricted external surface, or parallel cache is introduced.

### WPK — runtime Kanban board and WP4 board-driven trial

- Persist the board at `<data-dir>/vonix/kanban.json`, using the same canonical
  runtime data directory as existing mode state. Do not add a second agent or
  policy registry.
- Keep the six states, task/evidence/history fields, and transition checks in
  `crates/zeroclaw-channels/src/kanban.rs`. Board capabilities are explicit
  entries in the existing risk-profile `allowed_tools` source; an empty list
  does not implicitly open this new surface.
- The CLI uses `zeroclaw task --profile <alias> add|list|state`; Discord uses
  the reserved `/task add|list|state` path before model routing. The
  Orchestrator profile may bind one editable board message in its Discord
  thread; later accepted mutations update that same message when the adapter
  supports it.
- The system fixture trial proves Backlog -> Ready -> In Progress -> In Review
  -> Done with real local Git commit/tree and Cargo test evidence, refusal of
  completion without evidence, and reviewer checkoff by a different profile.
- Live Discord delivery, bot credentials, provider calls, external repository
  effects, and deployment remain blocked or not performed.

### WP5 — integrated local candidate and handoff

- Assemble the local candidate configuration and documentation, then run
  read-only checks appropriate to the changed surfaces.
- Capture command output or a named artifact for every acceptance item. Mark
  missing portal, account, GitHub, Discord, provider-auth, or live-service
  evidence `BLOCKED`.
- Acceptance: WP0-WP4 local evidence is linked, remaining external effects are
  explicitly deferred, the candidate is ready for Sol's one final review, and
  no intermediate review gate is added.

## Evidence ledger template

Use this ledger for the next implementation pass. `BLOCKED` means the proof is
unavailable, not that the requirement is satisfied.

| WP | Claim/evidence required | Source or artifact | Status |
|---|---|---|---|
| WP0 | Candidate root, branch, HEAD, preserved `upstream` remote, pinned tag/commit | `git status`, `git remote -v`, `git show`, tag object | PROVEN locally |
| WP0 | Work remains on Oro's box; no external effects | dispatch authority and this plan | DECISION |
| WP0 | Vonix private GitHub fork exists | GitHub repository/portal proof | BLOCKED — account authority unavailable |
| WP1 | Named roles, canonical references, durable mode/session binding, and failure-isolated router wiring | `examples/vonix-agent-team/config.toml`, `crates/zeroclaw-channels/src/orchestrator/mod.rs`, targeted unit tests | PASS locally; exact commands in `docs/evidence/vonix-agent-team-build-report.md` |
| WP2 | Multiple Discord aliases, per-alias presence, DM/thread/mention/address routing, operator mode switch | `crates/zeroclaw-config/src/schema.rs`, `crates/zeroclaw-channels/src/discord/mod.rs`, offline routing/persistence tests | PASS locally; live proof BLOCKED |
| WP2 | Bot created, intents enabled, invited, and live message round trip | Discord Developer Portal and live channel transcript/log | BLOCKED — portal/account authority unavailable |
| WP3 | Codex route marker | owner-provided live marker result | PROVEN by dispatch record |
| WP3 | Grok installed with default `grok-4.6` | local CLI/version plus owner/live environment observation | PROVEN/OBSERVED; config recheck not required for this package |
| WP3 | OMP lists `deepseek-ai/deepseek-v4.1-flash-1017` | owner/live inventory observation; local recheck hit read-only DB | OBSERVED; fresh local recheck BLOCKED |
| WP3 | Provider authentication and live completion | credentials/live provider call | BLOCKED — not authorized |
| WP3 | Mode presets enforce provider/model, runtime, tools, paths, approvals; starter profiles wire existing skills/cron/MCP/memory/identity | starter config, existing policy/runtime sources, local config/policy tests | PASS locally; provider completion BLOCKED |
| WP4 | Disposable orchestrator -> builder -> reviewer harness with commit/test/read-only evidence | `tests/system/vonix_agent_team_harness.rs` | PASS locally; board trial included |
| WP4 | Setup/secret/profile/thread/mode/limitations documentation and safe starter files | `docs/book/src/contributing/vonix-agent-team.md`, `examples/vonix-agent-team/` | PASS locally |
| WPK | Persistent six-column board, fields/history, permissioned transitions, CLI/Discord routes | `crates/zeroclaw-channels/src/kanban.rs`, `src/task_cli.rs`, `crates/zeroclaw-channels/src/orchestrator/mod.rs` | PASS locally — focused tests include cross-thread and cross-process concurrency, schema/recovery matrix, and route dispatch; channel lib suite green; CLI check green |
| WPK | Cross-process serialization, schema validation, bounded backup recovery | `crates/zeroclaw-channels/src/kanban.rs` | PASS locally — advisory file lock + process gate, unique staging, one bounded backup, fail-closed pair |
| WPK | Board-driven fixture trial with real commit/tree/test evidence and negative evidence control | `tests/system/vonix_agent_team_harness.rs` | PASS locally — runs the production CLI handler and the reserved `/task` grammar |
| WPK | One editable Discord board message and concise state notes | Channel trait/Discord adapter/orchestrator path; no live token | OFFLINE route-level integration and limit handling tested; live proof BLOCKED |
| WP5 | Full integrated team proof and review | local report plus Sol review record | READY FOR SOL REVIEW; live/external claims BLOCKED |

## Local source map

The existing architecture and feature claims are grounded in these repository
surfaces: `docs/book/src/agents/overview.md`,
`docs/book/src/agents/multi-agent-setup.md`,
`docs/book/src/agents/internals.md`,
`docs/book/src/providers/routing.md`, `docs/book/src/providers/configuration.md`,
`docs/book/src/channels/discord.md`, `docs/book/src/tools/skills.md`,
`docs/book/src/tools/mcp.md`, `docs/book/src/architecture/config-lifecycle.md`,
and the canonical schema in `crates/zeroclaw-config/src/schema.rs`.

## Validation and effects

Validation commands, exit codes, test counts, and explicit external blockers
are recorded in `docs/evidence/vonix-agent-team-build-report.md`. Do not
commit. Do not create a fork, bot, PR, credential, deployment, or live
message. **EFFECTS=NOT_PERFORMED.**
