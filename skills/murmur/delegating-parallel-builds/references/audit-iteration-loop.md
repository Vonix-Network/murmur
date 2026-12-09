# Audit-iteration loop — multi-version release loop until findings drop below threshold

When the user has committed to "no shortcuts, iterate until 100%" or "loop until the audit comes back clean" or similar open-ended quality-first directive (typically overnight or multi-hour unattended sessions), a **single adversarial verification pass** is not sufficient. Each wave of fixes introduces new defects that only surface against the newly-integrated HEAD. The correct shape is a **release loop with escalating version bumps**:

```
v1.3.0 = feature wave
   ↓ merge, build green
audit-round-1 (parity + perf, parallel)
   ↓ delivers findings + suggested v1.3.1 workstreams
v1.3.1 = close v1.3.0 findings (parallel Y-β)
   ↓ merge, build green
audit-round-2 (same shape)
   ↓ delivers new findings (may include regressions introduced by v1.3.1)
v1.3.2 = close v1.3.1 findings
   ↓ merge, build green
audit-round-3
   ↓ delivers findings
... loop until an audit round returns no findings above the agreed floor (typically P3-and-below only)
```

Each iteration is a real SemVer patch release. Each version is functional and could ship. The loop stops when the current-round audit returns only P2/P3 items or nothing above the operator's chosen floor.

## When this applies

- User asked for "100%" / "iterate until clean" / "no shortcuts, ship it right" / "overnight, wake up to a done thing"
- Total wave budget is measured in HOURS, not minutes
- The change touches wide surface area (schema + producers + consumers + config + tests)
- Standing subagent-approval is granted
- The user is NOT watching each version release — the loop runs unattended and the final version ships whatever survives

Don't use this shape for:
- Single-file fixes
- Time-boxed work ("get this done in 30 minutes")
- User is actively watching each intermediate release

## The pattern

### 1. Version-bump discipline per iteration

- Each audit round → each iteration = one SemVer patch bump (v1.3.0 → v1.3.1 → v1.3.2 → ...).
- Reserve minor bumps (v1.3.0 → v1.4.0) for feature waves, not audit-close-out waves. Audit fixes are always patch releases even if they touch broad surface — the design contract is unchanged, the implementation catches up to it.
- **Version-bump owner discipline:** designate ONE subagent per iteration as version-bump owner. Dispatch that subagent LAST (not in the parallel Y-β wave — as the serial Y-γ wave after all others merge). That subagent owns `gradle.properties`/`Cargo.toml`/`pyproject.toml` version, the `PLUGIN_VERSION`/`__version__` constant, and the `CHANGELOG.md` `## [x.y.z]` section covering ALL other subagents' deliverables. Because it dispatches after peers merge, it sees the final integrated CHANGELOG and can write comprehensively.

### 2. Audit dispatch shape (round N)

Between iterations, dispatch **2 parallel read-only audit subagents** against the just-merged HEAD:

- **Parity audit** — compare merged HEAD against upstream open-source references (CoreProtect, Ledger, Prism for the VG case; substitute whatever authoritative references exist for your domain). Bidirectional — gaps AND advantages. Grade P0/P1/P2/P3 with file+line citations both sides.
- **Perf audit** — hunt for regressions introduced by the previous wave. Explicitly list "these findings were fixed by v1.3.N and should NOT re-flag" in the audit prompt. Focus on new hot paths, new caches, new off-thread workers, new prepared-statement paths. Grade findings same scale.

Both audits are STRICTLY read-only. No file edits, no git, no gradle. Delivered as stdout summary → parent parses.

Audit prompts MUST include:
- Explicit "already-fixed" list from previous iterations (avoid re-flagging)
- Exact base commit hash
- File+line citation requirement per finding (no hand-waving)
- Wall-clock budget (typically ≤ 15-20 min per audit)
- Suggested next-iteration workstream shape in report format

### 3. Between iterations: parse + plan

Parent thread reads both audit reports, dedupes findings, groups by severity, then:

- **P0/P1** → become the next iteration's mandatory workstreams
- **P2** → fold into the next iteration if a natural pair exists (e.g. P2 on the same file as a P1)
- **P3** → deferred to future iterations OR "ship as-is with `-known-limitations.md`"

The next iteration's `NIGHTSHIFT-vX.Y.Z.md` plan doc is written from the audit findings, one wave per addressed finding (or grouped waves for related fixes).

### 4. Terminating condition

The loop stops when **BOTH** audits return no findings above the agreed floor. Typical floors:

- **Strictest:** no P0/P1/P2 — only P3 or nothing. Real overnight sessions typically land here after 2-4 iterations.
- **Ship-safe:** no P0/P1 — P2 acceptable if documented in `-known-limitations.md`.
- **User-defined:** whatever the user said counts as done ("no correctness bugs" / "no user-visible regressions" / "I'm happy").

If the audit finds P0 in iteration N+3+ (a persistent regression), **stop the loop and surface to the user.** Continuing past 3-4 iterations without convergence means the design has a structural gap that iteration can't close — needs human judgment. Common cause: the "already-fixed" list in the audit prompt was inaccurate and reviewers keep re-flagging closed items.

### 5. What each iteration's fresh audit MUST specifically hunt for

Each round-N audit gets progressively more suspicious of the PREVIOUS iteration's specific changes. Round-2 audit finds MORE than round-1 audit not because reviewers are smarter but because it has more surface to inspect (round-1 wave's additions). Round-2+ audit prompts MUST include the recurring-defect-classes hunts:

- **Config-record widening without reload-path plumbing** (see main SKILL.md adversarial reviewer section)
- **"Coverage illusion" — dispatched files that never activate** (same)
- **Server-thread lock reintroduction after an off-thread hop** (see `references/lock-on-server-thread-anti-pattern.md`). When round-N fix routes previously-server-thread work off-thread and adds a `synchronized` / `ReentrantLock` to serialize it, round-N+1 audit MUST grep every entry point that acquires that lock and verify none is on the server / tick / event-loop / UI thread. Real session: VG v1.3.7 DD1 → EE1 mirror-image fix.
- **Write-path twin of a fixed read-path** (see below)
- **Dead API surface — shipped scaffolding no producer calls** (see below)

Both first two fired hard in the VonixGuardian v1.3.1 audit round-2:
- 2 P0s from config-widening pattern (X1 `storage`, X8 `rollback` both never plumbed through `Guardian.reloadConfig`)
- 3 P0s from coverage-illusion pattern (X2/X3/X4/X7 all put mixin files under `mc-*/forge/**/mixin/` with no forge mixin config — 100% dormant)

These two classes account for 5 of 5 P0s in round 2. **They are not hypothetical — they are the two dominant round-2 defect classes across every session that widens a config or adds registration-dependent files.**

**Write-path twin of a fixed read-path (round-3+ defect class).** When round-N closes a config-widening defect on ONE code path (e.g. `reloadConfig` uses canonical 12-arg ctor instead of 9-arg lossy one), the SAME bug almost always exists on the write-side twin (e.g. `/vg config set` → `withValue`/`withActions` still use the 9-arg lossy ctor when constructing the new config to persist). The fix subagent sees only the path it was asked to fix; the audit subagent sees the whole codebase. Round-N+1 audit MUST grep for every remaining call site of the pre-widened constructor. Real session (VonixGuardian v1.3.2 → v1.3.3): Y3 fixed reload path P0-1 canonical ctor; round-3 audit found 88 sites (11 cases × 8 cells) of the identical bug on `/vg config set`. Z1 in v1.3.3 fixed all 88 sites. **Prompt template:** "This wave closed defect X on path Y. Grep for every remaining call site of the pre-fix pattern (`grep -n 'new <ConfigRecordName>(' <all-source-files>`). Any occurrence with less-than-canonical arg count is the round-N+1 twin."

**Dead API surface — shipped scaffolding no producer calls (round-2+ defect class).** When a wave widens an INTERFACE / SCHEMA / SUBMITTER API (adds nullable columns, adds overloads, adds new record fields, adds new event methods) BUT no producer path calls the new API and no consumer path implements it, the wave looks shipped in `git log --stat` but the feature is inert. The config toggle flips a value nothing reads. Real session (VonixGuardian v1.3.1 → v1.3.2): X1 added 5 nullable NBT columns + `EventSubmitter.submitXxxNbt(...)` default overloads + `WorldMutator` interface NBT overloads. Zero loader cells called the overloads; zero `WorldMutator` implementations overrode them; zero `RollbackEngine` branches on `hasNbt()`. Enabling `persistNbt=true` widened the schema and inserted NULLs; rollback ignored them. **Prompt template:** "Verify the interface widening in wave X actually round-trips end-to-end. For each new method on the API surface: grep for callers (producers) AND grep for overrides (consumers). Both must be non-zero for the wave to be non-dead. Report any where either count is 0."

## Real session data (VonixGuardian 2026-07-03 overnight)

| Version | Waves | Audit findings closed | Time (delegation wall-clock) |
|---|---|---|---|
| v1.2.7 | 8-cell chat routing fix | pre-loop feature wave | ~40 min |
| v1.3.0 | W1a/W1b/W1c/W4/W5 parallel + W2 solo + W3 solo | 3 P0 + 4 P1 perf items | ~2 h |
| v1.3.1 | X1 solo + X-β (7 parallel) + X6 solo | 3 P0 parity + 7 P1 parity + 3 P1 perf | ~2 h |
| v1.3.2 | Y1 solo + Y-β (Y2 + Y5 parallel) + Y3 solo | 4 P0 (round-2 findings) + 4 P1 + P2/P3 polish | ~2.5 h |
| v1.3.3 | Z1 + Z2 + Z4 parallel + Z3 solo | 1 P0 (write-path twin) + 3 P1 (dormant Forge natural blocks + hopper + fill/setblock) + 2 P2 (reload swap order, autopurge race) | ~1.5 h |

Round-2 audit findings that led to v1.3.2:
- P0-1: reload constructor bug (config-widening pitfall, both X1 and X8)
- P0-2/P0-3: forge dormant mixins (coverage-illusion pitfall, all 4 X-β waves that added mixins)
- P1-1: X8 explosionSupplementalReach dead knob (same as P0-1, boot side)
- P1-3/P1-4: attribution memory O(n) sweeps (new hot-path issue, X3/X7 introduced)

Round-3 audit findings that led to v1.3.3:
- P0-A: `/vg config set` write-path twin of v1.3.2's reload fix (88 sites across 8 cells) — the "write-path twin" defect class
- P1-A/B/C: 15 more dormant Forge mixin files (natural blocks / hopper / fill+setblock) — "coverage illusion" survived Y2 because Y2 only fixed X2/X3/X4/X7 mixin dormancy, not the other 5 Forge-side wave outputs
- G-Y3-1/G-Y3-2: reload swap order + autopurge finally race (subtle P2s Y3 introduced)

**Terminal iteration was v1.3.3 in this session's actual roll.** Round-4 audit was expected to return only P3-or-below findings; if not, v1.3.4 would fire the same shape. The user profile / standing rules did not set a hard iteration cap — the natural cap is "when audits converge on P3-only or nothing above the operator's floor."

## Explicit gap acknowledgement over faked coverage

When a subagent can't cleanly close a P0/P1 gap in its wave scope (e.g. Forge has no event for `DispenserBlock#dispenseFrom`; hopper transfers have no direct event and require sampling), the subagent MUST acknowledge the gap explicitly in code comments + PERF-NOTES + CHANGELOG rather than fake coverage. Dispatch prompt language:

> "Where a fallback is genuinely uncatchable via <mechanism> on this platform, ACKNOWLEDGE THE GAP explicitly in code comments + docs/PERF-NOTES-<version>.md rather than fake coverage. Fabric/NeoForge cells with wired mixins remain the canonical path."

Real session: v1.3.3 Z2 could close BURN/IGNITE/FADE/FORM/SPREAD/LEAVES_DECAY on Forge via `BlockEvent.NeighborNotifyEvent` diff-based classifier. DISPENSE had no clean fallback — the subagent documented that explicitly in code + PERF-NOTES + release notes rather than emitting garbage rows. Users on Forge cells get accurate "DISPENSE not audited here, use NeoForge for full coverage" documentation; audits do not re-flag it as a bug in the next round.

Without this rule, a subagent under pressure to "close every finding" will fabricate half-working coverage that the next audit round catches as a NEW P0. Explicit acknowledgement is the escape valve that keeps iteration converging.

## Watchdog integration

The file-backed wave status tracker (`references/file-backed-wave-status-tracker.md`) is essential for this loop. Each iteration's waves run under the same tracker; between iterations the watchdog reports `all waves complete` and the parent tick dispatches the next audit round. The watchdog only needs to know about "in-flight waves" via `<STATE_DIR>/active-waves.json` — empty list means audits or reconciliation, populated list means real work in flight.

For truly unattended runs, the parent should write `<STATE_DIR>/DONE` when the terminating condition fires. Watchdog sees DONE and self-terminates the cron job (auto-cleanup). No orphaned watchdogs after the session ships.

## Anti-patterns

- **Single audit pass declared "the audit"** — subagents miss most of round-2 findings even with adversarial verification because they don't know to hunt for the two recurring pitfalls. Iterate.
- **Skipping the parity audit if only perf audit is available** — parity audits find COVERAGE gaps that perf audits can't. Both are needed.
- **Treating every audit finding as mandatory-fix** — P3 items are deferrals. Loop past P3 iteration is diminishing returns.
- **Iteration without version bumps** — the version bump is the checkpoint. Without it, a mid-loop crash loses the entire wave's context. Each iteration produces a real tag-worthy commit even if you're not tagging live.
- **Same subagent does round-N audit AND round-N+1 fix wave** — always dispatch fresh audit subagents (no context contamination) even if that means paying the discovery cost each round.
