# Semantic vs test-gate release readiness

## The trap

You just shipped a release with:
- `git diff --check` clean
- Full core test suite green (939/939 tests)
- All 8 loader cells compileJava green
- Full 8-jar CI matrix green
- Prior audit wave reported `0 P0 / 0 P1 / 0 P2`
- Tag pushed, GitHub release published with SHA256SUMS

You told the user "release-ready" or "the mod does what it's intended to do."

**You were wrong to conflate these.** Green tests + green CI + zero-findings audit report proves:

- The code compiles.
- The code passes the tests we wrote.
- The code does not violate the contracts we thought to write tests for.

It does NOT prove:

- The producer→gate→queue→DAO→rollback chain wires the RIGHT `Guardian.submit*` for each real MC event.
- Every `ActionType` switch arm in `RollbackEngine` actually reverses the mutation its producer emitted.
- Every mixin declared in source is actually registered in `vg.mixins.json` and firing at runtime.
- Every `PermissionNode.*` maps to a real Brigadier `.requires(...)` in every one of the 8 cells.
- Every `QueryParser` token round-trips through `QueryCompiler` as bind-only SQL with no injection surface.
- Every DTO field the API advertises actually reads a DAO column that migrations created.

Prior VG release cycles hit exactly this class of bug AFTER a "clean" test gate:

- v1.2.1: mixin config declared but plugin never wired → dead code at runtime, tests green.
- v1.3.3 Z2/Z3: 21 Forge mixins compiled, refmap never generated, zero rows on Forge worlds.
- v1.3.5 BB1: `ConfigLoader.migrateForwardCompat` used pre-X8 back-compat ctor → silently reset `Rollback` config to defaults on every migration path. All tests passed because they tested defaults.

## The distinction to draw in every "is it ready?" conversation

**Test-gate readiness**: does the code satisfy the checks we wrote?

**Semantic-intent readiness**: does the code do what it was intended to do?

Green test gate is necessary but not sufficient. Semantic-intent readiness requires an ADDITIONAL, route-partitioned, read-only audit that reasons over source against the documented intent (docs, CoreProtect parity matrix, per-route contracts) — NOT against the same tests that already passed.

## When to escalate to a semantic audit

Escalate BEFORE claiming "release-ready" / "does what it was intended to do" / "no functionality issues" / "everything is wired correctly" when ANY of these apply:

- The user asks in those exact terms. Do not answer from green tests alone.
- The release touched producer wiring, mixin config, dialect-branching SQL, or command-tree registration.
- The release is going to a public mod portal (CurseForge / Modrinth) or to more than one fleet server.
- The prior release's post-mortem mentioned a "tests-green, prod-broken" bug of this shape.
- Any part of the audit trail is a subagent-authored "release-gate" report and you did not personally re-verify its findings against source.

## What a semantic audit actually looks like

A semantic audit is NOT another test run. It is a fan-out of read-only agents each pinned to a disjoint slice of the codebase, tasked with answering per-finding:

> **"Was the code intended to do X? Does it actually do X? Show the call chain and evidence."**

Route partitioning that has actually worked on VG (2026-07-05, v1.3.8, 30-route plan):

- Rollback correctness (block, container/item, entity/hanging/portal, explosion sidecar, plan/undo) — 5 routes
- Query and permissions (parser, compiler, LP+fallback, blacklist/pre-log) — 4 routes
- Producer chains: core + all 8 loader cells — 7 routes
- Fabric fleet mixins (per cell) — 4 routes
- Command surface across 8 cells — 2 routes
- Storage/DAO/migrations/backend-copy — 3 routes
- Attribution / purge / logfile — 3 routes
- Public API / config / diagnostics — 2 routes

Each agent gets:
- The read-only CONTRACT (no source/config/gradle/test edits, no builds except targeted `:core:test --tests <pattern>`, no git/push/live-server).
- Its exact report path (`reports/R##-<slug>.md`).
- A ROUTE-SCOPE file list (only files it may open).
- Its INTENT source-of-truth (which docs/tests define "intended behavior" for that route).
- A verification-command budget (at most 5 `:core:test --tests <pattern>` invocations).

Report shape (every route, identical):

```
## Findings
| sev | file:line | intent (doc:line) | actual behavior | evidence | one-liner |
```

Severity: P0 blocks release (data-loss / crash / mis-attribution / silently-broken feature),
P1 correctness bug behind a config or rare path, P2 docs vs code drift, P3-DOCUMENTED intentional.

Verdict per route: PASS (0 P0/P1) / CONCERN (P1, no P0) / FAIL (P0).

Bottom line per route: YES / NO / PARTIAL — does this route DO WHAT IT'S INTENDED TO DO?

## Dispatch discipline

- Concurrency 8 leaf subagents at a time even when the profile allows more; keeps gh/gradle probe contention low and each agent has full toolset headroom.
- Budget: 30 calls soft, 50 hard cap per agent; ~8 min soft, 15 min hard.
- Parent's job after the wave: dedupe cross-route findings into `findings-rollup.md`, then `decisions.md` with the verdict.
- The parent NEVER auto-fixes P0/P1 findings. It surfaces them and waits for approval.

## What NOT to say between claiming "release-ready" for the code

Before the semantic audit runs, do NOT say:

- "no functionality issues seeable in the code"
- "everything is wired correctly"
- "the mod does what it was intended to do"
- "semantically release-ready"

These are ONLY true after the route-partitioned audit lands with 0 P0/P1. Until then, the honest answer is: *"tests + CI green, but semantic-intent audit has not been run."* The user should hear the distinction the first time, not after they push back on a wrong claim.

## Reference plan template

The template for the 30-route dispatch, INTENT-INDEX shape, per-agent CONTRACT, and rollup format lives with the wave directory (`.hermes/waves/<date>-<version>-post-release-semantic-audit/`) — regenerate each release, do not reuse across versions. The route list will drift as the codebase grows.
