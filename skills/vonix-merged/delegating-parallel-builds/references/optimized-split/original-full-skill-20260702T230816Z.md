---
name: delegating-parallel-builds
description: Dispatch multi-wave parallel subagent builds — budgets, toolsets, recovery, verification.
version: 1.1.0
tags: [delegation, subagents, orchestration, parallel, build]
---

# Delegating Parallel Builds

Use this when the user authorizes a big multi-component build that can be split across **independent disjoint trees** and dispatched in parallel via `delegate_task`. Typical shape: one Phase 1 backend already exists, and you need to land Phase 2 / Phase 3 / content seeding / public UI all at once, with checkpoints between waves.

This skill is the lessons learned from real overnight builds — the pitfalls listed here ALL bit me on real sessions. Honor them. See also: `references/no-op-subagent-detection.md` (verify completed subagents produced work), `references/wave-0-shim-commit.md` (Wave-0 shim: pre-commit shared-file edits to sprint parent before dispatch; sub-branch per lane).

## Wave sizing — this user's default is ONE BIG WAVE

WeedMeister (Vonix) has stated explicitly and repeatedly: **"Preferabbly always one large wave when doing development and large changes like this."** When you catch yourself about to ask "should I split this into 2-3 waves?" — don't. Fan the whole thing out at once, accept the integration risk, and resolve conflicts on the main thread post-wave.

This preference overrides the general "cheap wave 1 → validate → expensive wave 2" pattern that appears elsewhere in this skill. For Vonix projects the wall-clock cost of serialized waves is worse than the integration cost of one large parallel wave, because:

1. Vonix builds have byte-similar sister trees (8-cell mod, 5-service backend) where each subagent's file ownership is naturally disjoint.
2. The user is watching and can un-block a stuck merge instantly.
3. Post-wave `git status` + union merge + build gate is a cheap main-thread reconciliation that WeedMeister prefers to see than a stalled two-hour wave-1-only.

Fleet deploys still canary → fanout (that's a SAFETY property, not a wave-sizing choice). Dev waves default one-big.

## When this applies

- User said something like "build the rest", "while I sleep", "you work in parallel", "dispatch subagents", "use delegation"
- The work decomposes into 3+ files or modules with no cross-dependencies inside one wave
- Total scope > 5 tool calls of main-thread work per component
- You have standing user approval to use subagents (check user profile / memory; some users prefer single-threaded)

If the work is small (one file, one fix), just do it in the main thread — delegation overhead isn't worth it.

## The "ultracode" pattern — pre-loaded surgical dispatch, max fan-out

> **Reference: Claude Code's `ultracode` is the canonical inspiration.** It's an Opus 4.8 session setting (`/effort ultracode`) that pins `xhigh` reasoning + auto-orchestrates Dynamic Workflows: Claude writes a JavaScript orchestration script that fans out parallel subagents (up to 1,000 per run, 16 concurrent on typical hardware). One request can chain multiple workflows automatically (understand → change → verify). Three first-class patterns: **fan-out**, **adversarial verification**, **tournament selection**. Intermediate results live in script variables, keeping the main context clean.
>
> Hermes' `delegate_task` is the mechanism we use to approximate the same shape (different runtime, similar discipline). When a Hermes user invokes `$ultracode` / "use a fleet" / "fan out", they are asking for these three patterns + max-fan-out + pre-loaded surgical instructions, not a casual 3-agent dispatch.

### The three first-class patterns (run all three when the task warrants)

**1. Fan-out** — the foundational pattern. N subagents work in parallel on disjoint slices of the work. Parent synthesizes. Use when:
- Coverage matters (analyze every file in a directory, port a change across N sister trees)
- Work is genuinely parallelizable (no shared write paths after the wiring discipline)
- Total scope > 5 tool calls per slice

**2. Adversarial verification** — after a fan-out wave produces output, a SEPARATE subagent reviews each output adversarially. Specifically NOT the same subagent that wrote it. Use when:
- Quality bar is high (security audit, public release, critical refactor)
- Subagent output will be trusted without manual review otherwise
- The cost of a missed bug exceeds the cost of one extra subagent

The critic's prompt MUST be specific. "Is this correct?" produces vague endorsements. Working template:

```
You are reviewing <artifact-path> produced by another subagent.
Your job is to find problems. Look specifically for:
  - <domain-specific failure mode 1>
  - <domain-specific failure mode 2>
  - Off-by-one / boundary conditions
  - Unhandled error paths
  - Places the implementation diverges from <CONTRACT.md / spec>
  - Security / lifecycle / concurrency issues
Do NOT summarize what it does. Only report problems.
For each problem: file:line + 1-line description + suggested fix.
```

Real example: VonixGuardian v1.0.0 pre-release. Wave 1 = 10 parallel module-builder subagents. Wave 2 = 1 adversarial reviewer subagent reading every Wave 1 output with the template above. Caught 6 issues (4 SQL parameterization gaps already fixed but worth verifying, 1 missing AutoCloseable, 1 thread-safety doc gap). Adversarial wave cost ~1 subagent budget, surfaced things the parent's main-thread audit missed.

**Second worked example, June 2026 (VonixGuardian v1.1.0 CP-1:1 port):** Wave 1 = 2 builders (core parser + reference cell). Wave 2 = 7 sister-tree ports. Wave 3 = 1 adversarial reviewer with explicit checklist (sister-cell drift, CP spec divergence, suggestion-provider coverage, parser gaps, alias presence, consumer wiring, help-text consistency, permission-node completeness). Output written to `/tmp/wave3-adversarial-report.md` with severity buckets (CRITICAL / HIGH / MEDIUM / LOW). **Caught 1 CRITICAL** (`Purge.run` called `dao().purge()` directly, bypassing PurgeEngine's CP-spec minimum-age safety floor — silently propagated to all 8 cells via the reference) and **4 HIGH** that would have shipped to operators: radius tab-completions didn't suggest the `#nether`/`#overworld`/`#end` shortcuts the parser accepted; parser stored those shortcuts as bare tokens (`"nether"`) when the DAO column held canonical (`"minecraft:the_nether"`) — would silently return zero rows; action suggester only emitted `+`/`-` variants for 5 of 12 actions; `logout` accepted by parser but missing from suggester. None of these would have been caught by the builder subagents' own `compileJava` verification or by smoke-boot — they're spec-fidelity bugs that require a CP-spec-armed reviewer to spot. **Without the adversarial wave, all 5 would have been operator-discovered post-release.** Cost: 576s + ~48 tool calls of one Opus subagent. ROI: enormous.

**Make the adversarial reviewer's output a markdown file with severity buckets, not a summary in the response.** The reviewer should `write_file` to `/tmp/wave<N>-adversarial-report.md` with `## CRITICAL / ## HIGH / ## MEDIUM / ## LOW` sections, each finding formatted as `<file>:<line> — <1-line description> — <suggested fix>`. Then the parent `read_file`s the report and fans the CRITICAL+HIGH fixes back across cells via main-thread propagation (single-pass Python `read_file → str.replace → write_file` against the deterministic old/new blocks works great when the bug is structurally identical in all sister cells). MEDIUM and LOW get deferred to a follow-up vN+0.0.1 release with the report itself cited in the deferred-list.

**The reviewer prompt MUST be specific about what counts as drift vs. accepted delta.** Real Wave 3 prompt for sister-cell verification:
```
The ONLY accepted deltas from the reference are:
  - Package name (v1_20_1 → v1_XX_X)
  - p.level() vs p.level (1.18/1.19 field, 1.20+ method)
  - sendSuccess(() -> msg, false) vs sendSuccess(msg, false) (1.20+ supplier, pre-1.20 direct)
  - ResourceLocation constructor variant (if cell uses fromNamespaceAndPath due to 1.21.1 deprecation)
ANY OTHER DIFFERENCE between sister cells is a bug. Report file:line and the divergence.
```
Without that explicit list, the reviewer flags every package-name change as "drift" and the report is noise. With the list, the reviewer knows exactly which differences are expected and flags only the real bugs.

**3. Tournament selection** — N subagents independently produce competing implementations of the SAME goal. A judge subagent (with weighted numeric scoring criteria) picks the winner or synthesizes. Use when:
- Multiple valid approaches exist and "best" is the goal (algorithm choice, UI layout, error-handling strategy)
- Creative / optimization tasks where exploring the space beats committing to one path
- Cost is justified by quality differential

Judge prompt must use weighted numeric scoring:

```
Three implementations exist at <path-A>, <path-B>, <path-C>. Score each on:
  1. Correctness (40 points): handles all test cases in <test-file>?
  2. Readability (30 points): would a senior engineer approve in code review?
  3. Performance (20 points): avoids unnecessary computation / allocations?
  4. Edge cases (10 points): null / empty / boundary / concurrent inputs?
Pick a winner. If no implementation wins on all axes, propose a synthesis
naming exactly which sections to take from each.
```

Numeric scoring forces real tradeoffs. Vague comparative prompts produce vague comparative answers.

### When to chain all three vs only fan-out

For routine multi-component builds (port a feature across 7 sister trees, build 5 disjoint modules from a spec), **fan-out alone is sufficient**. Adversarial / tournament add cost and the cost is only justified when quality matters more than throughput.

For high-stakes work, the canonical chain is:

```
Wave 1 — fan-out: N builder subagents produce the deliverables
Wave 2 — adversarial: 1 critic subagent finds problems in each Wave 1 output
Wave 3 — fix: parent (or 1 subagent) applies the Wave 2 fixes
Wave 4 — verify: parent runs the actual smoke test (subagents lie about verification — see pitfall #4c, #7b)
```

For tasks where the design itself is uncertain (which algorithm? which UI shape? which error model?):

```
Wave 1 — tournament: 3 builder subagents independently produce competing designs
Wave 2 — judge: 1 judge subagent picks winner / synthesizes
Wave 3 — implement: parent uses the winning design as the contract for fan-out
Waves 4+ — fan-out + adversarial as above
```

### Comparison / audit fan-outs (not just builds)

The three patterns above assume the deliverable is CODE (build a feature, port a change, refactor a module). They apply just as cleanly to **read-only comparison and audit work** — the ultracode shape maps onto "compare product A to product B across N dimensions" or "audit codebase for M classes of bugs" without any modification. Do not restrict fan-out to builds.

**Comparison fan-out shape (VonixGuardian vs CoreProtect, July 2026 session):**

The user asked for a "complete difference matrix" between two products. First-pass single-thread answer was thin — user pushed back with "are you sure that's all." Escalated to `$ultracode` shape with 6 disjoint dimension-owner subagents + 1 adversarial wiring auditor running in parallel:

- Wave 1a (parallel, 6): each dimension gets a subagent — commands, actions/events, storage/schema, config/perms, API/ecosystem, modded-runtime. Each owns a disjoint `/tmp/<scope>/wave1-NN-<dim>.md` deliverable file (no wiring-file races because there is nothing to wire — the outputs are DOCS, not code).
- Wave 1b (parallel with 1a, 1 subagent): adversarial audit of the *codebase being compared* — hunt for wiring bugs, silent switch defaults, sister-cell drift, ordering bugs. Runs concurrently with 1a because it reads different territory (source, not docs).
- Wave 2 (parent thread, no subagent): synthesize the 7 reports into 2 canonical docs — the comparison matrix and the actionable findings list. Commit, push.

Key discipline for comparison/audit fan-outs:

1. **Pre-freeze the authoritative reference.** Before dispatching, `web_extract` the external docs (or `read_file` the source-of-truth spec) into a stable `/tmp/<scope>/REFERENCE-SNAPSHOT.md`. Every subagent quotes from this file, not from live web. This is the equivalent of the `SHARED-CONTRACTS.md` pattern in pitfall #2a — the docs are the contract.
2. **Every claim MUST cite `file:line` (for source) or `<snapshot>:<section>` (for external docs).** Write "no invention" as a hard rule in every subagent's `context`. Without this, subagents hallucinate plausible-looking facts and the report looks authoritative but is wrong.
3. **Use ✅ / 🟡 / 🟥 / ❌ / ❓ severity markers uniformly.** Specify them in each subagent's context so the reports are visually mergeable when the parent synthesizes.
4. **Disjoint output paths per subagent** — no wiring-file race because reports are the deliverable, not registry edits. Parent concatenates.
5. **First-pass thin answers on hard comparison questions are a signal to escalate, not a signal to just retry harder.** When the user's follow-up is "are you sure that's all" or similar, that IS the ultracode trigger — jump to fan-out immediately, do not do another shallow single-thread pass.

**Audit-only fan-out shape (parallel wiring auditor):**

The wave-1b subagent's `context` field is worth studying — it enumerated 13 specific areas (A-M) to inspect with concrete guidance for each ("look for silent `default -> false` in enum switches", "verify guard order X before Y before Z", "check @SubscribeEvent priority in all 4 sister cells"). Result: 1 CRITICAL + 4 HIGH + 3 MEDIUM + 2 LOW findings + 11 verified-clean subsystems in one wave.

The value of the checklist approach: the audit deliverable includes both the bugs found AND the subsystems that were checked and found clean. "11 subsystems verified CLEAN" is the same weight of information as "1 CRITICAL bug" for the operator — it shows what was audited, not just what broke. Every audit subagent's report should have a `## Verified clean` section listing the checked subsystems by name, so the operator knows the coverage was real, not spotty.

**Ping-pong-of-severity pattern for the deliverable:** the final comparison / audit doc reads better when it opens with an executive summary that carries **both** the ahead-of-CP wins AND the behind-CP gaps in the SAME section — mixed, not separated. Real reviewers scan the ahead/behind split for the first few items; a doc that hides the bugs three sections down feels like a whitewash. Lead with the CRITICAL findings; let the wins share billing.

### What invoking `$ultracode` actually means

User typing `$ultracode` / "use a fleet" / "ultracode it" / "fan out" is asking for the WHOLE pattern, not just "spawn some subagents":

1. **Compute the gap matrix / file partition on the main thread first.** Pay 5 main-thread tool calls to save N×5 across the fleet's discovery budget. The matrix becomes the contract every subagent quotes.
2. **Pre-write every diff in the dispatch goal/context.** Not "explore the codebase and figure out how to add X" — "in `<file>` between lines `<a>` and `<b>`, add this exact 12-line method." Subagent verifies + adapts for local imports, doesn't redesign.
3. **Fan out to the actual hardware limit.** Check `delegation.max_concurrent_children` in `~/.hermes/config.yaml` BEFORE planning the wave — never assume the default. Real session (June 2026): the skill said "3–10 on Hermes today" but the live config showed `max_concurrent_children: 100`, meaning I artificially capped at 7 when I could have dispatched 30+ in one wave. Don't trust skill-baked numbers for live infra limits; grep the config. Total fleet across waves can be 20–50 with that cap. Claude Code ultracode tops at 16 concurrent / 1000 per run for comparison.
4. **Explicit `FILES YOU OWN:` + `DO NOT TOUCH:` blocks** per subagent dispatch. Pitfall #7 + #9 prevention as INPUT discipline, not output recovery.
5. **Decide whether adversarial / tournament waves are warranted** for the specific task before dispatching. High-stakes → yes. Routine → fan-out alone.
6. **Parent owns the wiring + verification.** Subagents produce additive code in their own files. Parent does the registry edits between waves. Parent runs the real smoke test (not subagent self-reports).

Sample dispatch shape (real session, VonixGuardian CoreProtect 1:1 port, June 2026):

```
GOAL: Implement CP 1:1 command surface + tab hints on mc-1.20.1/forge ONLY (reference cell).
CONTEXT:
  Repo: /root/DEV/VonixGuardian on branch v1.1.0-cp-fidelity
  Authoritative spec: https://docs.coreprotect.net/commands/

  FILES YOU OWN:
    MODIFY: mc-1.20.1/forge/src/main/java/.../GuardianCommands.java
    CREATE: mc-1.20.1/forge/src/main/java/.../GuardianSuggestions.java

  DO NOT TOUCH:
    - core/** (other subagent owns parser changes)
    - mc-1.18.2/**, mc-1.19.2/**, mc-1.21.1/**, mc-1.20.1/fabric/** (Wave 2 ports)
    - Any build.gradle, settings.gradle, gradle.properties (parent owns versioning)

  SURGICAL CHANGES (8 items, pre-specified):
    1. Add `Commands.literal("co").redirect(...)` after the existing /guardian alias
    2. Add short-alias literals i, l, rb, rs — l/rb/rs need their own filter arg branch
    3. Pagination: detect `[0-9]+` or `[0-9]+:[0-9]+` first token before greedy filter
    4. Rollback/restore: default r:10 if qf.radiusSel() == null and player source has position
    5. Wire /vg near calling Lookup.runWithFilter with "r:5 t:1h", player-only
    6. Add /vg consumer subcommand with pause/resume/toggle children
    7. Update Help.run with full CP-style help (every flag + hash listed)
    8. NEW FILE GuardianSuggestions.java with these exact SuggestionProvider methods: [list]

  STOP-AT: gradle :mc-1.20.1:forge:compileJava clean. Do NOT push, do NOT bump version.
```

That dispatch is ~80 lines of context and the subagent spends ~3 tool calls on discovery + ~30 on implementation, instead of ~25 discovery + ~25 implementation. 2x effective throughput per subagent.

### Anti-patterns under standing fan-out approval

- **"Explore the codebase and figure out how to add X"** goals. That burns budget on rediscovery. Parent does the discovery once and ships the result to every subagent.
- **Skipping adversarial verification on security-sensitive work** because "the builder subagent said it was clean." Subagent self-reports are not verification (pitfall #4c, #7b).
- **Tournament selection for routine implementation** where one valid approach is obvious. Tournament is expensive — only when "best" is genuinely the goal and the space is open.
- **Dispatching 3 when 8 are disjoint.** Artificially capping the fleet wastes the whole point of the pattern.
- **Subagent-runs-subagent recursion** for free fan-out scaling. Hermes allows orchestrator children up to `max_spawn_depth`, but each level adds coordination overhead and the parent loses verification visibility. Use it for clearly nested decomposition, not as a "spawn moar" multiplier.

### How this differs from Claude Code's ultracode (and why it matters)

| Aspect | Claude Code ultracode | Hermes `delegate_task` |
|---|---|---|
| Activation | `/effort ultracode` session setting | User invokes `$ultracode` → I dispatch explicitly |
| Orchestration | Claude writes JS script with parallel subagent calls | I author `delegate_task(tasks=[...])` with per-task context |
| Concurrency | 16 concurrent, 1000 per run | 3–10 concurrent (config-dependent) per wave |
| Auto-trigger | Yes — Claude decides per task | No — I decide and dispatch |
| Context isolation | Script variables hold intermediate state | Subagent tool results return as messages |
| Chained workflows | One request → understand → change → verify automatically | I chain waves manually |
| Patterns | Fan-out + adversarial + tournament as first-class | All three available but I have to remember to use them |

The MEANINGFUL CONSEQUENCES of these differences:
- **I don't get auto-trigger.** When user asks for "ultracode it," I have to manually identify whether the task is big enough for fan-out, whether adversarial verification is warranted, and whether tournament selection is the right shape. Default if unclear: fan-out + adversarial. Skip tournament unless the design is genuinely open.
- **My concurrency cap is lower.** Plan waves around 3–10 concurrent, not 16. Total-fleet 20–30 across waves is the realistic ceiling.
- **My context is hotter.** Subagent results come back as messages in my window, so I should explicitly tell subagents to write deliverables to `/tmp/<task>-report.md` rather than dumping into the summary, to keep my context manageable across waves.
- **I have to think about wiring proactively** (pitfall #7a, #9) because there's no Claude-orchestrated JS script to coordinate — I AM the orchestrator.

When the user says "ultracode," they're authorizing the FULL pattern from Claude Code's playbook, mapped onto Hermes' primitives. Don't dispatch a single fan-out wave and call it ultracode — that's just delegation.

## The wave pattern (use this every time)

0. **For "port the feature set of upstream X to our codebase Y" tasks: build a gap matrix FIRST.** Before any waves dispatch, run a single audit subagent (or do it on main thread if cheap) to produce `<topic>-gap-matrix.md` that classifies every feature of the upstream as ✅ FULL / 🟡 PARTIAL / 🟥 STUB / ❌ MISSING in your codebase, with file:line cites for each claim. This is the source of truth for all subsequent waves — without it, parallel subagents will independently re-discover the same gaps and duplicate analysis effort. Real session (VonixGuardian CoreProtect port, June 2026): 38KB gap matrix took one Opus subagent 10 minutes; the resulting Wave 1 dispatched 6 parallel agents against a disjoint priority-ordered fix list with zero overlap and zero rework. The matrix doubles as the user-facing scope document.

1. **Plan all waves up front** — write them to `NIGHTSHIFT.md` (or equivalent) with explicit "what's IN scope per wave" and "what's OUT of scope". This is your contract with future-you when context compresses.
2. **Pre-define every cross-subagent contract in the plan doc.** Before dispatching, the plan markdown MUST contain explicit code blocks for: (a) every shared data schema (JSON shapes on disk, type definitions, struct fields), (b) every command/event name + signature the backend will expose to the frontend, (c) every public trait/interface a wave-A subagent produces and a wave-B subagent consumes. Then **paste the same code blocks verbatim into each subagent's `context` field**. This single discipline is the difference between integration that just works and 2 hours of writer/reader schema reconciliation (see pitfall 4b). Real wins from one big session: a "Schema contracts (pre-defined)" section in the v0.6 plan listed the exact Provider trait Rust types, the Tauri command surface, the event payloads, and the TS interfaces. Three parallel backend subagents and three parallel frontend subagents all landed compatible code on first integration. ZERO schema-mismatch fixes were needed across 6 subagents.
3. **Dispatch up to 3 subagents per wave** (system cap is `delegation.max_concurrent_children`, usually 3). Anything more = split across waves.
4. **Between waves: verify on the main thread.** Restart services, hit health endpoints, run smoke tests. Do NOT chain waves blindly.
5. **Commit between stages — every time AND push live.** Each wave's deliverable lands as its own git commit before the next wave starts, with a self-contained rollback hint in the commit message ("Rollback: `git reset --hard <prev-sha>` returns to <state>"). **Push the commit to origin immediately — do not batch pushes across waves.** This is non-negotiable for any user who has ever said "always commit between stages" or "make sure there's a commit for easy rollback" — that preference becomes a standing rule, not a per-task ask. Pushing live serves three things: (a) the user can see active development in real time on GitHub, (b) CI workflows fire per-commit instead of all at the end, (c) if your session crashes mid-wave, the wave's work is durable on origin. Real correction (VonixGuardian CP-1:1 wave, 2026-06-30): user explicitly asked "make sure commits are made to github live during updates to show active development" after Wave 1 sat local-only until Wave 2 finished. Patch flow per wave now:

   **PUSH IS PART OF THE COMMIT STEP, not a separate batched action.** Real session (VonixGuardian v1.1.0, 2026-06-30): parent batched 3 main-thread commits locally across Wave 1 + Wave 2 setup before pushing. User had to ask "make sure commits are made to github live during updates to show active development." Commits-without-push hide progress, kill the visible-dev-feed value, and break collaboration (CI doesn't fire, GitHub UI shows nothing happened). **The rule:** every `git commit` is immediately followed by `git push` to origin, including the parent-thread commits that wire up subagent waves. Batching pushes "until the wave is done" is the anti-pattern. If a wave produces 6 commits, that's 6 push operations — fine, they're cheap.

   **Post-wave parent recovery includes pushing.** When a subagent writes + verifies code but exits before its own `git commit` (common at `max_iterations`), the parent's recovery sequence is: `git status` → `git add` → `git commit` → **`git push`**. The push is part of the recovery, not a separate later step. Same applies when the subagent committed locally but didn't push (subagents in single-task delegations often can't push because credentials don't propagate or weren't authorized) — parent picks up the slack.
6. **Update working plan after each wave** — append a status checkpoint. If context compresses mid-shift, this is what survives.
7. **Final wave is always verification + report.** Write `MORNING-REPORT.md` (or equivalent) with files-touched, DB-state, errors, operator-checklist.

## Standing approvals to look for

Some users grant a standing "subagents OK whenever optimal" approval — e.g. "you can use subagents for any future workflow if its optimal" or it shows up in the user profile / memory as "standing approval to use subagents for big builds." When that approval is in scope, you do NOT need to ask before dispatching. Just plan the waves, commit between them, and report what landed. Conversely, absence of that approval means default to single-threaded unless the user explicitly OKs the dispatch.

### "Build whatever makes us faster" = open-ended fan-out trigger

When the user gives an OPEN-ENDED quality/speed directive — "build whatever makes us faster and more industry grade", "do whatever you think is best", "make this enterprise-grade", "go", "do it" in response to your proposed multi-tool list — that's not "build the one obvious tool." It's an authorization to fan out across the whole proposed surface in parallel.

**The recognition shape:**
- You proposed an N-item shortlist (4-6 tools to build, or 4-6 cleanup tasks to do)
- User responded with a generalized YES (not picking one item, not narrowing scope, not asking for more detail)
- That's the fan-out trigger. Dispatch N subagents in parallel against the shortlist.

**Real session (2026-06-30, fleet toolkit build):** proposed 4 new fleet tools + a script-cleanup audit. User said "Build whatever makes us faster and more industry grade." Dispatched 5 subagents in one wave (4 tool builders + 1 cleanup auditor) using a pre-written `pterolib.py` shared library as the integration contract. All 5 returned clean in <3 minutes. The script-cleanup subagent independently overruled one of my suggested defaults (kept `upstream_geckolib_mention_check.sh` because it found an active cron job — exactly the right call). Total wall-clock: ~3 minutes for what would have been 30+ minutes of sequential work.

**The "build a tool that replaces N MCP calls" pattern as a first-class delegation target:** if the operator is doing the same multi-step MCP loop for the third time, the next user ask should trigger a tool-build subagent, not another loop. Threshold: 5+ MCP calls saved per use × 3+ recurrences. See `pterodactyl-game-server-ops` skill's `references/tool-call-efficiency-and-fleet-toolkit.md` for the concrete recipe and the shared-library pattern (`pterolib.py` → `fleet_*` subcommands → `fleet` wrapper) that proved reusable across 4 sibling subagents.

**Anti-pattern:** treating "build whatever makes us faster" as one-tool-at-a-time. The phrase invites parallel build, not serial.

## The 5 pitfalls that will bite you

### 1. File-toolset subagents write at mode 600

`delegate_task` subagents with only `toolsets: ["file"]` have no `terminal` access — so no `chmod`. Their `write_file` lands at root-only mode 600. nginx (or any non-root service) returns 403 → user sees "Fragment missing" / "Couldn't load".

**The fix:** after EVERY subagent wave that wrote files served by nginx (or any non-root daemon), main-thread runs:

```bash
chmod -R a+rX <every directory the subagent touched>
```

Or include `terminal` in the subagent's toolset so it can chmod its own outputs. Trade-off: `terminal` adds noise to the subagent's tool budget.

**This pitfall hit me twice in one session.** Once on admin SPA pages (subagent wrote to `/var/www/<project>/public/admin-pages/`), once on Astro `dist/` after a build. The fix is documented in the `vonix-network` skill specifically, but applies to ANY server-served path.

### 2. Subagents can burn entire budgets on discovery

A subagent that needs to know the codebase before writing code can spend all 50 API calls just reading files. Result: zero deliverables, useful discovery notes in the summary.

**The fix:** when re-dispatching after a budget burn, **bake the discovery facts into the `context` field** of the new dispatch. Lift the "what I learned" section straight out of the failed subagent's summary and paste it into the next attempt's context. The new subagent skips discovery and goes straight to writing.

See `references/recovery-pattern.md` for a worked example.

### 2a. Pre-written contracts in `context` actually prevent pitfall #4b at scale

When the wave dispatches a writer-and-reader pair (or N writers of the same shape), the schema-drift fix in #4b is to **write the contract once and paste it verbatim into every subagent's `context`**. Real session: 5 sibling repos dispatched in parallel (web, control plane, worker, Discord bot, infra) all referencing the same `SHARED-CONTRACTS.md` quoted verbatim — hostnames, ports, env var names, DB schema, API response shapes. **Zero schema-mismatch fixes needed across 5 subagents**, including across language boundaries (Rust ↔ TypeScript ↔ Python ↔ SQL).

**The full discipline:**
1. Before dispatching, write `SHARED-CONTRACTS.md` (or equivalent) under the infra/parent repo with every cross-subagent contract as a code block.
2. Each subagent's `context` field includes the literal path: `Canonical contracts: /path/to/SHARED-CONTRACTS.md (quote verbatim, do NOT invent field names, ports, hostnames, or env var names).`
3. Subagents read it, quote from it, never paraphrase.
4. If a contract changes mid-wave, the parent edits `SHARED-CONTRACTS.md` between waves — never inside a subagent.

Cost is ~5–10 minutes of pre-dispatch authoring. Saves hours of integration debugging. Use for any wave with 2+ subagents whose outputs interact.

**Second worked example (VonixGuardian, 2026-06-26):** 10 parallel subagents built every package of a CoreProtect-equivalent mod's `core/` engine (action / config / query / queue / logfile / storage / rollback / perms / theme / command / event). Each subagent's `context` pointed at a frozen `SHARED-CONTRACTS.md` covering: package layout, ActionType enum (with stable DB ids), Action record (verbatim field list), SQL schema, DAO interface, QueryFilter grammar, queue contract, log-file JSON shape, command tree, event payloads, config record. Result: **63 source files, 216 passing JUnit 5 tests, 0 failures, clean `:core:test` on first run.** Two minor contract amendments were needed and the parent applied them between waves (sentinel-list alignment, MySQL reserved-word column rename) — exactly the "parent edits the contract" discipline, not a subagent. The wave hit the integration target on first try.

### 2a-bis. Pre-defined contracts cover SHAPES, not METHOD NAMES — parent must read actual subagent output before wiring

Specific to language-strict facades (Java interface impls, Rust trait impls, TS class implements, C# overrides) — the parent who writes the wiring/facade class after the wave AND was the same agent that wrote the contracts doc will get bitten by signature drift even though the wave was a success.

What happens: `SHARED-CONTRACTS.md` § "Action record" shows the FIELD names verbatim (`actorUuid`, `actorName`, `worldId`, `targetId`, `targetMeta`, `sourceTag`). That part the subagents implement correctly. But the contract is silent on whether the ActionBuilder's fluent method names mirror the field names (`actorUuid(...)`, `actorName(...)`, `worldId(...)`) or use shortened conversational ones (`actor(uuid, name)`, `world(...)`, `pos(...)`, `target(...)`, `meta(...)`, `source(...)`). The subagent picks ONE — almost always the field-name mirror, because that's what's in the contract. The parent then writes the facade from memory of the contract and reflexively uses the shortened conversational names because that's what reads nicely in the wiring code. Compile blows up with `cannot find symbol: method actor(UUID, String)` × N call sites.

**Real session (VonixGuardian Wave 1 → parent-wired Guardian.java):** facade had 18 compile errors on first attempt — `.actor(uuid, name)`, `.world(...)`, `.pos(...)`, `.target(...)`, `.meta(...)`, `.source(...)` everywhere. Subagent had implemented `actorUuid()`, `actorName()`, `worldId()`, `position()`, `targetId()`, `targetMeta()`, `sourceTag()` (field-name mirror). A regex sweep across the facade nearly fixed it but introduced collateral damage (100 errors after the regex pass because it matched `.world(...)` calls that should have been `.worldId(...)` but also rewrote a docstring word and the orphan `.targetMeta(blockMeta)` lines for params the contract didn't carry).

**The fix — parent's pre-wiring discipline:**

1. **Before writing the wiring/facade, dump the actual public surface the subagents shipped.** For Java:
   ```bash
   grep -hE '^\s+public \S+ \S+\(' <pkg>/*.java | sed 's/ {.*$//'
   ```
   For Rust: `cargo doc --no-deps` then grep `pub fn`. For TS: `tsc --declaration --emitDeclarationOnly`. The point is: read the *actual* signatures, not your memory of the contract.

2. **Write the wiring against that dump, not against the contract.** The contract was the input to the subagents; the dump is the truth on disk.

3. **If you must regex-rewrite a broken facade,** never combine multiple substitutions in one pass. Run them one at a time, run `compileJava` (or `tsc --noEmit` / `cargo check`) between each, and inspect the diff. A regex sweep that "looks right" can shred docstrings, kill orphan-param lines, or hit the wrong identifier. Better: just rewrite the file. A 300-line facade is faster to type cleanly than to surgically patch when 18 errors fan out across 80 lines.

4. **The contract's right job is downstream legibility (DAO column names, JSON fields, on-wire shapes), not upstream method names.** Don't try to constrain method naming in the contract — let subagents idiomatic-name within their own package, and let the parent adapt at the wiring layer. Adding method-name constraints to the contract makes it brittle without buying contract correctness.

**Smell test:** any wave where parent-thread post-wave wiring touches 5+ subagent-produced APIs is a sign-drift risk. Always grep the public surface before writing the wiring.

### 2c. `status: failed` with empty summary AND empty error — work likely DID land

A separate failure mode from #2b: subagent exits with `status: "failed"`, `summary: ""`, `error: "Subagent did not produce a response."`, often after `exit_reason: max_iterations`. Looks like a total wipeout. **It usually isn't.** The subagent ran out of budget while polishing (a `pnpm build`, a final commit, a verification curl) — but the bulk of the file writes already landed on disk. The empty summary just means it didn't get a turn to write one.

Real session: web-scaffold subagent went `status: failed` with no summary. `ls -la` of its directory showed ~20 files written (package.json, middleware.ts, three route groups, components.json, eslint config, CHANGELOG, LICENSE, etc.) — the entire scaffold minus the final `pnpm build` + commit step. Parent finished those two steps directly (`pnpm build`, fixed one route-group conflict, `git add -A && git commit`) in ~3 tool calls.

**The recovery shape:**
1. `ls -la` and `find` the subagent's expected output directory. Don't trust the empty summary.
2. Read the `tool_trace` array in the exit metadata — every `write_file` and `terminal` call is there, even with no summary. That's your file manifest.
3. Identify the cheapest path to "done" — usually one build verification + one commit. Do it in the parent thread, not a re-dispatch.
4. Only re-dispatch if the trace shows the subagent never got past discovery (no `write_file` calls).

This is the same shape as #2b but with the worse signal — the parent has to do the inspection #2b's `summary` field would have done.

### 2b. `max_iterations` exit with 90% delivered — parent finishes the loose ends

A subagent that hits `exit_reason: max_iterations` (50 tool calls used) AFTER doing the bulk of the work is the **most common big-task exit shape**, not a failure mode. Real example: 7 new files written, 6 modified, all core logic in place — but the gradle dep, the optional-dep TOML block, and the final summary doc didn't make it in.

**The fix:** read the subagent's `summary` field carefully — it usually self-reports the missing pieces ("did not complete: X, Y, Z" or "ran out of tool budget before finishing"). The parent then finishes those tiny remaining edits **directly with `patch`/`write_file`**, not by re-dispatching. Re-dispatching a 30-minute subagent for 3 small files is bad ROI.

**The Rust amplifier — and the "uncommitted-but-complete" shape.** In multi-wave Rust builds with axum/sqlx/reqwest/openidconnect-level dependency stacks, `max_iterations` becomes the *dominant* exit reason, not the exception. The compile loop eats budget: each new module triggers a `cargo check` (or worse, `cargo build --release`), each terminal call sits there waiting on the linker, and the budget is gone before the subagent ever reaches the `git add` + `git commit` step. **One real session: 5 out of 8 Rust subagents across 3 waves hit `max_iterations` with all files written, code compiling cleanly on disk, smoke tests passing locally — and zero commits landed.**

This is NOT a failure. The deliverable is on disk and it works. The parent's job becomes:

1. **`git status -s`** in the repo to enumerate everything the subagent left staged or untracked. The capital-letter `A`/`M` entries are already staged (subagent ran `git add` before its budget expired).
2. **Force the compile-loop verification on the main thread**, not by re-dispatching. `touch src/main.rs && cargo check` (a stale cache will lie), then a real release build, then a smoke test (`curl /healthz`, hit a 401-expected endpoint, etc.). Subagent verification claims are stale anyway — see pitfall #4c #7b.
3. **Commit on behalf** using a clear message that references the subagent's summary and includes a `Rollback: git reset --hard <prev-sha>` line in the body. This is a first-class workflow step in the wave, not a cleanup chore.
4. **Update the wave plan / BUILD-STATUS** with the actual commit SHA the parent created, not the SHA the subagent claimed.

**Plan for it explicitly in dispatch.** When the task involves Rust + sqlx + axum + any of {age, openidconnect, async-nats, reqwest, redis}, tell the subagent in the goal: *"If you run low on tool budget, prioritize getting code on disk and a clean `cargo check` over running `cargo build --release` and over running tests and over writing the summary doc. Parent will run the release build and commit."* This survives the budget cap and yields a higher hit rate.

**When `git add` was already partially done by the subagent,** the parent's first `git add` net (e.g. `git add Cargo.lock Cargo.toml src/`) may sweep up the second subagent's parallel deliverables that were staged simultaneously. The result is one mega-commit instead of two clean per-subagent commits. This is acceptable — relabel the commit message to cover both subagents' summaries rather than fighting the index. See real session: one Wave 3 commit landed 1,808 lines covering both operations-ledger AND Stripe-billing subagents because both had pre-staged.

**Anti-pattern:** treating `max_iterations` as "task failed" and re-dispatching the whole thing. The work IS done. Just finish.

**Rust-specific variant (very common):** Rust subagents working on cargo projects with non-trivial dep graphs (axum + sqlx + tokio + reqwest + async-nats + age + jsonwebtoken etc.) burn 20-30+ tool calls in the compile/check/fix loop alone. In one big session, 5 out of 11 Rust subagents exited at exactly 50 calls with full code on disk + zero commits. Pattern:

- All files written ✓
- `cargo check` run + warnings fixed ✓
- `cargo build --release` run + smoke test attempted, sometimes hit Postgres peer-auth or env-var hiccups that cost more calls ✗
- Out of budget before `git add` + `git commit`

**Fix for Rust dispatches: explicitly tell the subagent to STOP at `cargo check` clean.** Don't ask for `cargo build --release`, don't ask for a smoke test, don't ask for a commit. The parent runs all three on the main thread after the wave. This buys back ~15 tool calls and gets the subagent home with budget to spare. Sample context line: *"Stop when `cargo check` is clean. Do NOT run `cargo build --release`, do NOT smoke-test the binary, do NOT git commit. Parent will close the loop."*

This is much cheaper than max_iterations recovery, even with the slight added parent-thread cost.

**When to re-dispatch vs finish-in-parent:**
- Missing pieces are <5 small edits the parent can do directly → finish in parent
- Missing pieces are a coherent additional sub-task (e.g. "didn't get to the smoke test") → small targeted re-dispatch with only that scope
- Subagent reports it was actively confused / blocked mid-stream → re-dispatch with corrected context, not finish-in-parent (the existing work may be wrong)

**Plan for it up front.** When dispatching a task that's likely to push 40+ tool calls (anything with "create 7+ files, modify 6+ existing, write summary doc"), explicitly tell the subagent in the goal: *"If you run low on tool budget, prioritize the code over the summary doc — the parent can write the summary from your subagent summary."* This survives the budget cap.

### 2c. Rust/slow-compile subagents burn budget on the verify loop — exit with code on disk, NEVER committed

Strong specific case of 2b that bit a multi-wave Rust build (Vonix AI Ops, 11 subagents across 3 waves). Five hit `max_iterations` at 50 with deliverables 100% on disk but **uncommitted and `cargo check` unverified by the subagent**. Pattern was identical each time:

1. Subagent reads contracts doc + existing source (5–10 calls).
2. Writes all files (10–25 calls).
3. Hits `cargo check` failure — fixes one type/lifetime mismatch (5–10 calls).
4. Re-runs `cargo check`. Fixes again. Re-runs. Loop.
5. Budget exhausts before the green check AND before `git add`.

`cargo build` on a fresh dep tree pulls 200+ crates and takes 1–2 minutes. Each `cargo check` round-trip is 1 tool call but ~30s wall clock + 1 minute of context the model spends re-reading the error. Three iterations = 3+ minutes wall clock = budget hemorrhage.

**The fix is the parent-thread compile/commit pattern.** When the subagent shape includes Rust modules + `cargo check` + `git commit`:

1. **Tell the subagent in the goal: "Write the files. Run `cargo check` at most ONCE for sanity. Do NOT commit. Parent will compile and commit."** Sounds wrong (no per-task verification) but it's correct — every minute the subagent spends in the verify loop is a minute the parent could verify+commit in seconds.
2. **Toolsets:** include `terminal` so they can do the single sanity check, but instruct them that one compile attempt is enough — if it fails, report the failure verbatim and stop.
3. **Parent thread after the wave:** `touch src/main.rs && cargo check`. If clean, smoke-test, then `git add -A && git commit`. If not, read the error, surgical patch, retry.
4. **Don't `git add -A` blindly.** Check `git status -s` first — a sibling subagent's writes may already be staged (`A`/`M` capitals), which means all wave outputs land in one commit instead of the planned per-task split. Decide intentionally: combined commit (if logically coherent) or `git restore --staged <files>` then commit each task's tree separately.

**Real numbers:** Wave 2 had 2 Rust subagents, both hit max_iterations, both shipped working code. Parent took ~3 minutes to `cargo build --release` (1m46s), smoke test 4 endpoints, and commit twice. The "failed" subagents delivered everything; the parent just closed the loop they couldn't reach.

**This generalizes beyond Rust** to any toolchain with: (a) slow compile, (b) verbose error messages the LLM re-reads, (c) iterative fix-cycle behaviour. Includes large Next.js builds with type errors, Go modules with vendoring issues, Java with annotation processors. Whenever you see the subagent burn 5+ tool calls in a fix-loop, the pattern applies.

See `references/recovery-pattern.md` for the discovery-burn recovery pattern (different shape — that's when 0% was delivered).

### 3. Smoke tests must exercise tools that take input

Real session bug: dispatcher passed `handler({args, cfg, tenantId, userId})` to tool handlers, but every handler did `args?.query`. So `args.query` was always `undefined` because the real query was at `args.args.query`. Tools with NO input (list-everything, no-arg endpoints) worked by accident. Tools with input silently returned `bad_request`.

The Phase 1 smoke test only exercised input-less tools. Bug shipped to "verified done".

**The fix:** every smoke test suite MUST include:
- At least one input-less tool (sanity)
- At least one tool that requires a string arg
- At least one tool that requires multiple args
- At least one expected-failure path (bad input → graceful error)

A smoke test that's all-green for the input-less subset is **not** a passing smoke test. It's an undercover failure.

### 4. Restart + is-active + journalctl is the verification minimum

After any backend write, ALWAYS run all three:

```bash
sudo systemctl restart <service>
sleep 3 && systemctl is-active <service>
journalctl -u <service> -n 30 --no-pager --since "10 seconds ago" | grep -iE "error|warn|fail"
```

`is-active` alone can return `active` while the service is crash-looping mid-stderr-flush. The journalctl tail catches that. Skipping the journalctl check is how I shipped a broken restart twice.

### 4b. Schema mismatch between sibling subagents' deliverables

When you dispatch wave-1 subagents that produce **a writer and a reader** of the same data shape (subagent A writes JSON files, subagent B reads them), both sides invent their own field names from the same English description in your `goal` field. Result: one writes `focus_symbols` / `snapshot_ref` / `priority`, the other expects `symbols` / `snapshot_path` / `magnitude`. The integration silently fails at run time even though both subagents' tests pass green.

**This is not a hypothetical.** Real session: a "watcher daemon writes tick-requests" subagent and a "skill reads tick-requests and decides" subagent ran in parallel. Both shipped 26+19 passing tests. End-to-end the first real run died on `KeyError: 'symbols'` because the field is actually `focus_symbols`.

**The fix — pick one of:**

1. **Pre-write the schema in your wave plan.** Before dispatching, write the exact JSON shape as a code block in `NIGHTSHIFT.md` (or directly in each subagent's `context`). Both sides MUST quote the same schema — no synthesis. Example:
   ```json
   // Contract: tick-request files at state/tick_requests/<ts>.json
   {
     "ts": 1234567890,
     "trigger": "string",
     "focus_symbols": ["BTC/USD"],
     "snapshot_ref": "/abs/path/to/snapshot.json",
     "priority": "urgent|normal|review"
   }
   ```

2. **Sequence them, not parallelize.** If subagent A's output IS subagent B's input, the dependency means they can't actually run in parallel — A's choice of field names is an input to B's task. Dispatch A first, capture the schema it actually shipped from its summary, then dispatch B with that schema baked into context.

3. **Add a shim later.** If you already burned the parallel dispatch and find the mismatch post-facto, write a compatibility translator in whichever module is easiest to patch (usually the reader). Document it as a known shim in the file with a comment so future you knows to consolidate.

**Smell test before dispatching writer + reader in the same wave:** can you write out the exact field names you expect on disk? If you can't, neither can the subagents — they'll guess differently. Write the contract first.

### 4b-bis. SCHEMA introspection before writing column-name configs (RAG indexers, ORM mappings, query builders)

A specific common shape of #4b that bit the VeltBot deploy (2026-06-27): a subagent was tasked to "write a RAG reindex script that pulls from these 4 source tables and embeds their content." Subagent named the SQL columns in the SOURCES config based on **what made sense** (`body`, `description`) — not what the actual schema had (`body_markdown`, `description` but `velt_site_pages` has no `body` field at all, mc_servers uses `pterodactyl_server_id IS NOT NULL` as a filter that excluded all 7 rows). Unit tests passed (mocked SQL). First real run blew up with `column "body" does not exist`.

**Three failure modes for one task shape:**
1. Column name wrong (`body` vs `body_markdown`).
2. Filter predicate wrong (`WHERE pterodactyl_server_id IS NOT NULL` matched 0 rows because nothing has the FK populated).
3. Public-flag gating (`WHERE is_public` returned 0 rows because seeded rows defaulted to `is_public=false` and nothing flipped them).

Each of these passes its in-process tests because the test mocks the SQL or seeds a happy-path row. Each fails on first contact with real data.

**The fix — make schema introspection a parent-thread step BEFORE dispatching any data-pipeline subagent:**

```bash
# Run BEFORE writing the subagent goal:
sudo -u postgres psql -d <dbname> -tAc "\d <every-source-table>" \
  > /tmp/schema-dump-<wave>.txt
# Then quote the dump verbatim into the subagent's context field.
```

Then the subagent's `context` field carries the real column names. No guessing, no test-mock divergence from production schema.

**Generalizes beyond Postgres / RAG:**
- ORM model definitions referencing existing tables → introspect the schema first.
- API client code consuming an upstream JSON shape → curl the live endpoint, capture the shape, paste into context.
- File-format parsers (CSV header rows, JSON shapes) → `head -1` the actual file, paste into context.

**Anti-pattern:** "the schema/file/API is in the docs at $URL, the subagent can look it up." It can — but it'll often guess instead, especially when the docs are slightly stale or differ from the deployed instance. Parent does the introspection ONCE, pastes verbatim, all subagents quote the same ground truth.

**Combined with default-flag gating:** if a subagent SEEDS rows into a table that has an `is_public` / `enabled` / `active` flag, the seed migration MUST explicitly set the flag — don't rely on the default. Real session: 42 FAQ entries and 23 site pages were seeded with `is_public` defaulting to `false`, then a downstream subagent's RAG indexer dutifully indexed 0 rows from those tables. Took a manual `UPDATE … SET is_public=true` to fix. Either set the flag in the seed migration, or document explicitly in the BUILD-STATUS / NIGHTSHIFT plan that the operator must flip them after.

### 4c. The "I wired everything up and cargo check is clean" lie

Specific to Rust + Tauri + multi-subagent waves, but the shape generalizes. A subagent's task includes "register your new commands in `lib.rs` invoke_handler". The subagent:
1. Creates the module (`known_hosts.rs` / `settings.rs` / `transfers/`).
2. Writes the `#[tauri::command]` wrappers in `commands.rs`.
3. Appends `pub mod ...;` to `lib.rs`.
4. **Skips appending to the `tauri::generate_handler![...]` macro** (or appended but a sibling subagent clobbered that line).
5. Reports "cargo check clean, 0 warnings".

It IS true `cargo check` is clean — because the unused commands are just dead code. The frontend's `invoke("get_settings")` will fail at runtime with "command get_settings not found", which the user discovers later.

**Hit this TWICE in one big build session:** once on `known_hosts_*` + `get_settings`/`save_settings` (wave 1), once on `save_window_state` (wave 3).

**The fix:** after every wave that adds Tauri commands, the parent does this verification on the main thread, NOT as a subagent task:
```bash
# Every #[tauri::command] in commands.rs MUST appear in the invoke_handler list
grep "^pub async fn\|^pub fn" src-tauri/src/commands.rs | sed 's/.*fn \([a-z_]*\).*/\1/' | sort > /tmp/declared
grep "commands::" src-tauri/src/lib.rs | sed 's/.*commands::\([a-z_]*\).*/\1/' | sort > /tmp/registered
diff /tmp/declared /tmp/registered
# Empty diff = good. Any line = unregistered command, fix it.
```

For event-emitting backends, same idea: every event name the backend `emit`s must have a matching `listen` registration somewhere in the frontend. Add a one-line grep to the wave's verification checklist.

**Anti-pattern:** "the subagent said `cargo check` was clean, ship it." Subagent verification is necessary but not sufficient for any deliverable that has a "register in N+M places" shape (commands in invoke_handler + capabilities/default.json, frontend types in api.ts + store.ts, event names in emitter + listener). The parent's job is to close that loop — the subagent has no visibility into how its output gets wired into the rest of the system.

### 5. `git add -A` in a project with pre-existing WIP captures stuff you didn't write

When you commit your audit/refactor changes for rollback safety, the working tree often already has untracked WIP from the user (`*.bak.<timestamp>` files, half-finished branches in `src/account/`, etc.). A reflexive `git add -A` then `commit` puts YOUR changes and THEIR cruft in the same commit. Rollback now also nukes their unrelated work.

**The fix — the two-commit pattern:**

1. **First commit = baseline snapshot.** Stage pre-existing tracked changes only (`git add -u`) plus any new files that are clearly the user's WIP. Message: `chore: snapshot pre-audit WIP for rollback baseline`. This becomes the safe rollback target.
2. **Second commit = your changes.** Now make your edits, then stage ONLY what you actually touched. Use `git status --short` to verify before committing — if you see `??` lines for backup files (`*.bak.*`, `*.orig`, `*.swp`), `git restore --staged` them or `git rm --cached` if they sneaked in.

Resulting log:
```
abc1234  your audit changes      ← rollback target #1
def5678  pre-audit WIP baseline  ← rollback target #2 (deeper)
```

Now the user can `git reset --hard def5678` to undo your changes while keeping their WIP, or go further back if they want both gone.

**Smell test before any `git commit`:** run `git diff --cached --stat` and confirm every changed file is something you actually intended to touch. If you see backup files, unrelated islands, or files outside your scope — stop, unstage, retry.

### 5a. `git status -s` capital-letter prefix = sibling already staged it

Variant of pitfall #5 specific to subagent waves. When you dispatch multiple subagents to the same repo, each that exits at `max_iterations` may have already run `git add` on its own files before timing out — `git status -s` then shows them with the **capital-letter prefix** (`M ` / `A ` in the first column, *index* status) instead of `??` (untracked).

If the parent runs `git add <files-from-subagent-A>` and then `git commit`, anything subagent B had pre-staged from THE SAME `git add` invocation's pattern also lands in that commit. Real example: dispatched ops + Stripe billing as parallel subagents to the same Rust repo. Both exited at max_iterations with staged files. Parent `git add`'d the ops files, intending one commit per logical unit; the staged billing files (Cargo.toml/Cargo.lock additions, src/main.rs edits) got swept into the ops commit, producing one 1808-line combined commit instead of two clean ones.

**The fix:** before staging anything when recovering parallel subagent waves:

```bash
git diff --cached --name-only    # what's already staged (sibling's pre-staged work)
git diff --name-only             # what's modified but unstaged
git ls-files --others --exclude-standard   # what's untracked
```

Decide explicitly:
- `git restore --staged <file>` to un-stage a sibling's work before your own `git add`, OR
- `git reset` (mixed) to clear the whole index, then add precisely what you want for each commit

The two-commit pattern from pitfall #5 still applies — just remember the unwanted "WIP" can come from a sibling subagent's index, not only from the user's working tree.

### 6. The build-vs-wire split: parallel for modules, sequential for integration

Big multi-component builds decompose into two distinct kinds of work that need different dispatch shapes:

- **Module work** (self-contained: new file under `agent/` or `backtest/`, new tests under `tests/`, no edit of existing production paths). These parallelize cleanly because each subagent owns disjoint files. Dispatch 3 at a time.
- **Wiring work** (touching shared production files: `handle_tick.py`, `notifier.py`, the systemd unit, the watcher main loop). Each wire-up depends on the upstream modules existing AND on a specific live integration point. **Do these sequentially in the main thread, not via subagents.**

Real session shape that worked: Wave 1 built 3 new modules in parallel (news_sentiment, catalysts, screener_cache — all self-contained, all passed tests). Wave 2 built 3 more modules in parallel (fill_stop_armer, funding_oi_scanner, kelly_sizing — same shape). Wave 3 was wiring: I did the 5 integration patches MYSELF on the main thread (ExecutionEngine constructor, handle_tick.py Kelly insert, handle_tick.py catalysts/sentiment/funding loaders, watcher background loops, etc.) because each one was a 5-30 line surgical edit on a file already touched by Wave 1/2 outputs. Then Wave 3+ went back to parallel for additive features (trade_journal, regime_detector_v2, param_sweep, two new strategies — again, self-contained).

**Smell test:** if a "task" is `<= 60 lines split across 1-2 existing production files`, do it in the main thread. Dispatch overhead (subagent boot + context load + safety re-reads) for a 30-line patch is bad ROI and risks the next pitfall.

### 7. Don't queue overlapping write paths across concurrent subagents

Within one `delegate_task` wave, multiple subagents writing to the SAME file path silently race. The runtime emits `[NOTE: subagent modified files the parent previously read — re-read before editing: /path/to/file]` warnings post-hoc, but by then both subagents have already shipped their version of the diff. Whichever wrote last wins; the other's edit is gone.

This bit me when a wave was scoped as "subagent A builds X, subagent B builds Y, subagent C also touches `agent/notifier.py` to add 4 new alert methods" — A/B/C all ran, then the next wave's subagent (which also edited notifier.py) showed "modified since last read" warnings 3 times.

**The fix:**
- **One subagent per shared file per wave.** If `agent/notifier.py` is being extended, exactly one subagent in the wave touches it. The others get the patched version in the NEXT wave's context.
- **Plan paths up front.** Before dispatching a wave, list each subagent's expected write paths. If two subagents share a path, restructure: either merge their tasks, sequence them, or extract the shared edit into the parent's pre-wave step.
- **Treat the "modified since last read" warning as a missed bug, not a notice.** If it appears, immediately re-read the file before the next edit — never trust your in-memory snapshot of the file after a subagent finishes.

#### 7a. Wire-up files (registries, AppState, module roots) are ALWAYS shared

When you split a backend into 3 parallel modules — `session/`, `transfers/`, `known_hosts.rs`+`settings.rs` — every subagent thinks its files are disjoint. They are NOT. Each module needs:
- A `pub mod foo;` line in `lib.rs` / `mod.rs`
- A field in the central `AppState` / `App` / DI container
- An entry in the command/route/handler registration list (`tauri::generate_handler![...]`, Express router mounts, Spring `@ComponentScan` glue, etc.)

If you instruct three subagents to "append your wiring to lib.rs at the bottom," **at least one of them will lose the race.** Real session: subagent C dutifully appended `pub mod known_hosts; pub mod settings;` + AppState fields + 5 `invoke_handler!` registrations + 5 `#[tauri::command]` wrappers. Subagent C also dutifully self-reported "cargo check clean, all wiring in place." By the time the parent re-read `lib.rs` and `commands.rs`, **none of subagent C's wiring was there** — sibling B's later write had clobbered it. The modules existed, but no command was registered and `cargo check` exploded on missing symbols.

This is the most expensive variant of pitfall #7 because the failure is invisible until integration. The subagent's `cargo check` passed at the moment they ran it — sibling B's write hadn't landed yet. The summary they wrote is honest about what they did, but stale by the time you read it.

**This bit me AGAIN** in a later session (Skyhook v0.6.0 agent build, wave 1). I had the skill loaded. I still wrote `APPEND-ONLY to src/lib.rs (only at end of invoke_handler list)` into each subagent's context. Three subagents raced. Wave 3 had to wire **14 missing commands**, two missing AppState fields, two missing `pub mod` lines. The instruction "append-only at the end" does NOT prevent the race — it just makes the parent's recovery slightly easier because the missing edits are localized.

**The fix — wire on the main thread, not in subagents:**

1. **Subagents create modules only.** Their deliverable is files under `src/foo/`, NOT edits to `lib.rs` / `commands.rs` / any central registry. Tell them explicitly: *"Do NOT edit `src/lib.rs` or `src/commands.rs`. Parent will wire your module after the wave."*
2. **Parent does the wiring sequentially after the wave.** Read each subagent's summary, note what they shipped (module path, public API, command names they expect to be registered), then make ONE clean edit to the registry files that adds all of them at once. This is ~10 lines of edits, takes 30 seconds, and removes the entire race.
3. **If you must let subagents wire** (because they need to verify their own `cargo check`), restructure: make wiring its OWN final sequential subagent after all module subagents finish. Pass it the consolidated context of every prior subagent's `pub mod` / field / command-list additions. One writer, no race.

**Dispatch template for a "modules only" wave**. Copy-paste into each subagent's `context` field:
```
FILES YOU OWN:
  CREATE: src/<your_module>/...
  CREATE: <test files>
DO NOT TOUCH:
  - src/lib.rs (parent wires `pub mod`, AppState field, command registry)
  - src/commands.rs (parent appends Tauri command wrappers)
  - <any other shared registry / DI container / route table>
Your deliverable is the module + its public API. The parent will integrate
your output with siblings' outputs on the main thread. If you think you
need to touch the wiring files to verify cargo check, STOP — your check
runs in a stale snapshot anyway because siblings haven't landed yet.
Report your module path + the exact list of:
  - pub mod lines you would have added
  - AppState fields you would have added
  - Tauri commands you would have registered (full function names)
```

This is **stricter** than "append-only" and removes the race entirely. The subagent's `cargo check` will fail on the missing wiring (because the wiring isn't there), but that's a **feature** — the subagent reports the symbols it needs the parent to wire, in the format the parent can grep and paste.

**Smell test before dispatch:** if your parallel waves all need to append to the same handler-registration macro / module-root file / DI container, you have a wiring-file problem regardless of how many subagents you have. Plan for the parent to own that file.

#### 7b. "Verified `cargo check` clean" from a subagent does NOT mean clean post-wave

A subagent that ran `cargo check` at the END of its tool calls saw a clean build **at that moment**. But:
- Sibling subagents in the same wave may write AFTER that check completes (no wave-wide synchronization point).
- The subagent's own appends to shared files may be silently dropped by the next sibling write.
- The integration error only appears when the parent reads the merged state.

**Mitigation:** the parent ALWAYS runs `cargo check` (or equivalent) on the main thread after every wave, before committing. Treat subagent verification claims as "this was true in their local timeline" not "this is true now." If the parent's verification fails, diff what's actually on disk vs each subagent's claimed deliverables — the lost edits will be the ones the parent re-applies.

### 8. Announce-then-detour: when you say "starting now", actually start

Real session impatience signal: parent said "Wave 0 — starting now" then spent the next 3 turns updating the skill library, polishing frontmatter, and writing canonical contract docs. Operator interrupted with "Are you gonna do the work?" — fair. The work was announced; the work didn't start.

**The rule:** the moment you tell the operator "dispatching now" / "starting Wave X" / "executing now", the very next tool call MUST be the actual dispatch (or the actual code edit, build, etc.) — not skill maintenance, not memory updates, not contract documentation polish, not status-doc writing.

**What's legitimate between announcement and dispatch:**
- The pre-dispatch contract authoring (SHARED-CONTRACTS.md per #2a) — but write it BEFORE announcing the wave start, not after.
- A single discovery command if it's a true blocker (e.g. `which docker` to decide whether to dispatch the docker-build verification step).

**What's NOT legitimate:**
- Skill library maintenance. Do that after the wave commits land, between waves, or in the wrap-up step.
- Status document rewrites. Update BUILD-STATUS.md after the wave finishes, not before.
- Re-reading skills you already loaded. Trust your loaded context.
- Generating memory entries about the architecture. The architecture is in the plan doc; memory captures durable user-level facts.

**The smell test:** after announcing "starting", ask yourself "is the next tool call going to produce a deliverable the operator asked for?" If the answer is "no, it's prep/admin/maintenance," you've drifted. Either un-announce ("one prep step first...") or skip the prep and dispatch.

This pitfall is specifically about parallel-build dispatch because that's where the gap between announcement and first deliverable is longest (multi-subagent dispatch is a single tool call but feels heavy, so the agent fills the void with adjacent work). Same anti-pattern shows up in long-running single-thread work too — same rule applies.

### 9. The "I have the skill loaded and I'm STILL going to violate pitfall #7a" pattern

A specific, embarrassing failure mode: the agent loads this skill, reads pitfall #7a ("wire-up files are ALWAYS shared, dispatch modules-only and let parent integrate"), writes an explicit `SHARED-CONTRACTS.md` for the wave, dispatches N subagents in parallel ANYWAY, and watches them collide on the registry file / facade class / shared interface exactly as pitfall #7a predicts.

**Real session, June 2026 (VonixGuardian Wave 2):** Loaded `delegating-parallel-builds`. Wrote a `SHARED-CONTRACTS.md` for cross-subagent type contracts (good — pitfall #2a). Dispatched 6 subagents in parallel where 4 of them needed to extend the same `EventGate.shouldLog` switch, the same `GuardianDao` interface, the same `QueryFilter` record. Result: 2 hit max_iterations mid-edit, 1 failed entirely with empty summary, 3 finished with code that compiled in isolation but fought each other for the shared files. Recovery took ~30 minutes of main-thread cleanup that wiped out the wall-clock savings of the parallel dispatch.

**Why the skill being loaded didn't prevent it:** pitfall #7a's example was Rust/Tauri-specific (`lib.rs`, `invoke_handler!`, `AppState`). When the current task was Java/Gradle, the agent didn't pattern-match the analogous shared surfaces — even though they were the same shape:
- The shared enum (`ActionType`) expansion was a registry write.
- The interface (`GuardianDao`) gaining new methods was a registry write (Mysql/Postgres/Sqlite subclasses had to override).
- The facade (`Guardian.java`) implementing the new interface methods was a registry write.
- The `EventGate.shouldLog` switch had to be exhaustive over the expanded enum.

Every single one of these triggers the "parent owns the wiring file" rule. The agent saw "modules-only" as a Rust idiom and missed that any expand-the-enum / extend-the-interface / extend-the-switch operation is the same class of problem.

**The rule, generalized beyond Rust:**

> If a wave's subagents will *individually* need to grow the same enum, the same interface, the same switch, or the same data class — that is a wiring-file write, regardless of language. Dispatch ONE subagent to do the wiring after the others land their *additive-only* code. Or do the wiring on main thread between waves.

**Concrete tells the agent missed and should grep for before any parallel dispatch:**

```bash
# If any of these grep hits include a file MULTIPLE subagents will edit, you have a wiring file:
grep -rn "switch (.*Type)" <repo-src> | head        # exhaustive switches over enums
grep -rn "public enum.*{" <repo-src> | head         # enums that subagents will extend
grep -rn "public interface" <repo-src> | head       # interfaces multiple subagents will add methods to
grep -rn "^public (final )?(class|record).*implements" <repo-src> | head    # facade classes
```

**Anti-pattern that bit the session:** "I'll let each subagent extend the enum / interface / switch in its own scope, and integrate after." The integration-after step is the wiring write. There is no "extend in your own scope" for a shared enum — every subagent's edit is a write to the same file. Last write wins; earlier writes silently lose.

**The fix flow that should have been used (June 2026 session, in hindsight):**

1. Wave 2a (single main-thread step, not a subagent): expand `ActionType` enum from 14→39 values. Expand `EventGate.shouldLog` switch to be exhaustive. Expand `GuardianDao` interface with the new methods + implement on the 3 JDBC subclasses with `throws UnsupportedOperationException("not yet implemented in wave 2a")`. Expand `Guardian.java` facade with stub implementations of the new EventSubmitter methods. **Compile clean before proceeding.**
2. Wave 2b (parallel subagents, 5 of them): each implements one of the new methods properly. Files are now non-shared because the shared shape is already laid down — subagent A writes the body of `submitBurn`, subagent B writes the body of `submitEntityChangeBlock`, etc. No collisions.
3. Wave 2c (single subagent): independent audit.

The wall-clock cost of doing wave 2a sequentially on main thread is ~10 minutes. The wall-clock cost of NOT doing it was ~30 minutes of recovery + 2 wasted subagent budgets.

**Smell test BEFORE dispatching a parallel wave**: write down every file each subagent will touch. If two subagents share even ONE file (registry, enum, interface, facade, switch), restructure the wave. Do not rationalize "they're appending to different sections" — they are not.

### 10. The README / shared-doc clobber on patch — heed the sibling-edit warning

A specific variant of pitfall #7 that bites *between* waves, not within one. The parent thinks it knows the state of a documentation file (README.md, CHANGELOG.md, BUILD-STATUS.md, NIGHTSHIFT.md, an admin page's HTML/JS) — usually because it wrote that file itself in an earlier turn. Then a Wave-N subagent edits the same file with its own additions. By Wave-N+1, when the parent tries to `patch` that file, two things happen:

1. The patch's `old_string` no longer exists verbatim (subagent rewrote nearby content), so the patch lands wrong or in the wrong place, OR
2. The patch tool surfaces a `_warning` like `<file> was modified by sibling subagent '<id>' but this agent never read it. Read the file before writing to avoid overwriting the sibling's changes.`

**The wrong response** is to ignore the warning and proceed, or to overwrite the file from your stale mental model. Either way you silently lose the subagent's content.

**The right response, in order:**

1. `read_file` the current state of the file BEFORE doing anything else.
2. Reconcile: keep the parts you wanted, keep the parts the sibling added, discard duplicates / Wave-1 scaffold cruft that the sibling left behind.
3. `write_file` the clean reconciled version. Don't try to surgically patch when two writers have been at the same file — the diff isn't worth it.

**Real session (VeltBot, 2026-06-27, Wave 3 cleanup):** parent dispatched a Wave-1-A scaffold subagent that wrote a stub README.md (`VeltBot — Vonix.Network public Discord support bot. See docs/.`). Two waves later, a sibling subagent extended the README with a build/run section. Parent then tried to `patch` the original one-liner H1 with a new H1 + Routing section. The patch landed — duplicate H1, sibling's Wave-1 scaffold paragraph stranded in the middle, "This is a Wave 1 scaffold" line still at the bottom. Patch tool emitted the sibling-edit warning. The fix was `read_file` the whole thing, then `write_file` a clean fresh README absorbing both intents.

**Smell test:** any README / docs / admin SPA file the parent wrote during Wave 1 and is editing again in Wave 3+ is a clobber risk. `read_file` first, even if you think you remember what's there.

### 12. DI orchestrator + new required field → silently fail-closed at runtime

Specific to dependency-injection orchestrators where the parent dispatches a "add new pipeline step" subagent (LLM judge, PII scrubber, reranker, etc.) and a sibling subagent owns the in-process test harness / canary script.

The new step subagent extends the orchestrator's `Deps` type with a required field (e.g. `judgeGroundedness: (...) => Promise<...>`). All real call sites get updated; production code compiles clean. **But the canary / smoke harness instantiates the orchestrator with a `Partial<Deps>` mock and falls back to a stub** — and the stub for the new field is usually fail-closed (returns 0, returns `false`, returns `kind: 'refuse'`). The harness then silently flips from happy-path to refusal-path for every test case; the new step "passes" because the canary "passes" — except it now passes by refusing everything.

**Real session (VeltBot, 2026-06-27, Wave 1 → final verify):** judge subagent added `judgeGroundedness` to Deps. Build clean, 162 unit tests pass. Canary regressed from 20/20 → 15/20 — all 5 "answer_from_context" cases became "refuse". Took ~3 minutes to spot because the unit test of the orchestrator with a mocked judge passed; the canary's `Partial<Deps>` mock just defaulted the judge to a fail-closed stub and the symptom was indistinguishable from a real refusal.

**The fix in the parent's verification step:**
1. After ANY wave that adds a required `Deps` field, the parent runs the FULL canary (not just unit tests) BEFORE declaring the wave green.
2. When the canary regresses on success-cases (was passing, now refusing), the first suspect is a new mock-deps default that flipped from happy-path to fail-closed.
3. Fix: update the canary's mock deps to supply the new field with a happy-path stub (`judgeGroundedness: async () => ({ grounded: 1, ... })`).

**Dispatch-time prevention for the new-pipeline-step subagent:**
> "If you add a required field to `Deps`, also update `scripts/canary.ts` (and any other test harness that instantiates the orchestrator) to mock the new field with a happy-path default. Run the canary AFTER you finish, not just unit tests."

This generalizes to any DI-style architecture: Express middleware chains, gRPC interceptor lists, plugin registries. New required step → audit every mock harness in the same wave.

### 11. JDK/toolchain version mismatch hidden behind "plugin construction failed"

A specific class of false-negative subagent reports that bit the VonixGuardian CP-1:1 wave (2026-06-30). 2 of 7 sister-tree subagents reported their cells were "compile-blocked by fabric-loom 1.7.4 vs Gradle 8.14 incompatibility" with this error stack:

```
> Failed to apply plugin 'fabric-loom'.
   > Could not create an instance of type net.fabricmc.loom.extension.LoomGradleExtensionImpl.
      > Could not create an instance of type net.fabricmc.loom.extension.LoomProblemReporter.
         > 'org.gradle.api.problems.ProblemReporter org.gradle.api.problems.Problems.forNamespace(java.lang.String)'
```

The error message names Gradle internals (`Problems.forNamespace`). It looks like a real Gradle-vs-plugin incompat. Both subagents stopped. The parent took the report at face value and was about to defer 2 cells out of v1.1.0.

**Real cause:** JDK 17 vs JDK 21. The project's CI workflow uses `jdk: '21'` for the `mc-1.21.1:*` matrix entries — MC 1.21+ requires Java 21 at runtime, and `fabric-loom 1.7.4` constructs its `LoomProblemReporter` differently under Java 21 vs 17 because the reflection probe for `Problems.forNamespace` succeeds on 21 and fails on 17. The Gradle-internals error was the symptom; the JDK mismatch was the cause.

Parent main-thread fix in seconds:

```bash
# Wrong: $JAVA_HOME=jdk17 used for everything
# Right: per-target JDK from the CI matrix
export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
./gradlew :mc-1.21.1:fabric:compileJava   # now BUILD SUCCESSFUL
```

**Generalizes to any toolchain with per-target language-version requirements:**
- MC 1.21+ → Java 21; MC 1.17–1.20 → Java 17; MC ≤ 1.16 → Java 8.
- Node 22-only deps in a repo that also has Node 18-only deps (per-package-script `engines`).
- Python 3.12-only async features in a repo whose CI still pins 3.10 for some modules.
- Rust msrv mismatches between sibling crates in a workspace.
- Android gradle plugin versions tied to JDK major version.

**The fix discipline:**
1. Before a parallel wave touches a multi-version project, **read `.github/workflows/*.yml` to find the language-version matrix.** That's the source of truth — not what's on your `$PATH`.
2. **Tell each subagent in the goal which JDK / Node / Python version to use** for its specific target. Don't assume the default works for every cell.
3. **When a subagent reports a "plugin/compiler can't construct" error**, suspect language-version mismatch BEFORE believing the plugin is broken. Try the version the CI matrix specifies for that target.
4. When validating post-wave, loop with the right JDK per target:
   ```bash
   for combo in "module1 jdk17" "module2 jdk21"; do
     set -- $combo; m=$1; j=$2
     export JAVA_HOME=/usr/lib/jvm/java-${j}-openjdk-amd64
     ./gradlew :$m:compileJava
   done
   ```

**Anti-pattern:** treating the subagent's error message at face value and recommending a plugin downgrade or version bump. Two minutes of `cat .github/workflows/build.yml` + matching `$JAVA_HOME` would have saved 30 minutes of debugging in the real session.

### 12. Subagents misattribute infrastructure failures as "tests failing"

Companion to #11. A reference-cell subagent reported "`:core:test` shows 2 failures — `cp_uNotch_t3d_aInventory`, `cp_uNotch_t5m_aInventory` — these come from the parser subagent's commit." Parent took it as a real test regression and was about to dispatch a fix wave.

**Real cause:** running `:core:test` with no profile filter forced Gradle to configure the full project, including the 1.20.1/fabric module that couldn't construct fabric-loom (JDK mismatch from pitfall #11). Gradle bailed at the configuration phase — never ran the tests. The "test failed" was a misread of `BUILD FAILED` during configure.

Main-thread reproduction with `-PbuildProfile=coreonly` or `:core:test --tests` filters:

```
CoreProtectFidelityTest > cp_uNotch_t3d_aInventory() PASSED
CoreProtectFidelityTest > cp_uNotch_t5m_aInventory() PASSED
BUILD SUCCESSFUL
```

Both tests passed cleanly. The "failure" was zero infrastructure away from the actual code.

**The fix:** when a subagent reports "N tests failing," the parent's first move is to reproduce those specific tests in isolation with the narrowest profile/scope flag possible:

```bash
./gradlew :core:test --tests '*FailingTest*' -PbuildProfile=coreonly
pytest path/to/test_module.py::test_failing -x
go test -run '^TestFailing$' ./...
cargo test --package mycrate failing_test -- --exact
```

If the targeted reproduction passes, the subagent was reporting a configuration-phase failure as a test failure. Do not dispatch a fix wave; investigate the configure-phase error instead (likely pitfall #11 or a sibling-write race per #7).

**Smell test:** subagent says "tests passed except for these 2." If those 2 are functionally identical to ones that did pass (e.g. same parsing pattern, same test class, same assertion shape), it's almost certainly an infrastructure misattribution, not a real failure. Reproduce before reacting.

### 16. Adversarial audits should hunt for stale-guard bugs — silent `default` in exhaustive switches that "will be fixed in the follow-up wave" and never were

Specific finding pattern from the VonixGuardian v1.1.5 wiring audit (July 2026), and one that generalizes to any codebase with enum-driven state machines going through multi-wave expansion.

**The shape:** an enum grows from N to N+M values across a series of releases. The first release adds a filter/gate/dispatcher method with a `default -> false` (or `-> throw NotImplemented`, or `-> Unknown`) explicitly commented as "these lands in a follow-up wave." The follow-up wave *does* land — new case arms are added to the dispatch method (`applyInverse` / `handle` / `render`), the follow-up wave's CHANGELOG advertises "N new handlers implemented." **But nobody removed the stale `default -> false` from the upstream filter.** The dispatcher's new case arms are now dead code — every row of that ActionType/EventKind/MessageType is filtered out before it reaches them.

Users report "the feature that was marketed as implemented in v1.0.3 returns 0 results." Cell-level tests don't catch it because there is no test asserting `isRollbackable(NEW_TYPE) == true`; the tests exist for the dispatcher, not for the filter.

**Real example (VG v1.1.5 audit):** `RollbackPlan.isRollbackable` at `RollbackPlan.java:96-108` had an explicit `default -> false` with the comment `// v0.1.0 expansion (15-39) lands in a follow-up wave; until the loader bridges wire mutators for them, treat as not-rollbackable so the engine refuses cleanly.` The follow-up wave was v1.0.3 — which did add 14 new case arms in `RollbackEngine.applyInverse` for `BURN`, `IGNITE`, `FADE`, `LEAVES_DECAY`, `BUCKET_FILL`, `FORM`, `SPREAD`, `BUCKET_EMPTY`, `STRUCTURE_GROW`, `PORTAL_CREATE`, `ENTITY_CHANGE_BLOCK`, `HOPPER_PUSH`, `HOPPER_PULL`, `HANGING_BREAK`. Because `RollbackPlan.build()` calls `isRollbackable` at line 60-63 BEFORE the engine ever sees a row, every one of the 14 new case arms was dead code. Users issuing `/vg rollback` on a dragon griefing spree got "0 planned." CHANGELOG v1.0.3 marketed "19 new rollback handlers" — 14 of them could not execute.

**Adversarial audit checklist item for this pattern:**

Grep for `default -> false`, `default -> throw`, `default -> null`, `default -> Optional.empty()` in every file that contains a switch on an enum that has grown across releases. For each hit:

1. Read the case arms above the default. Are they exhaustive over the current enum? If yes, `default` is dead — replace with an explicit listing so the compiler catches the next enum growth.
2. If NOT exhaustive, grep for the enum values that fall through to `default`. Do they have real implementations elsewhere (dispatchers, handlers, renderers)? If yes, the default is silently swallowing them.
3. Check the CHANGELOG or commit log for a release that "added handlers for the new types." That release is the one where the default should have been removed and wasn't.

**Also hunt the twin.** In the VG case there were TWO copies of `isRollbackable` — one in `RollbackPlan` (used) and one in `RollbackEngine` (unused, but drift-prone). Same silent bug in both. The unused one had drifted for two release cycles. Twin sources-of-truth for a rollbackability decision are their own smell — grep for `boolean isRollbackable`, `boolean canHandle`, `boolean supports` (or the codebase's equivalent) and see if there are multiple implementations of the same predicate.

**Dispatch-time discipline for audit fan-outs:** the audit subagent's `context` field should explicitly list this pattern as a first-class target. Sample checklist line:

> "Grep for `default -> false` (and language equivalents) in every enum switch. For each, verify the case arms cover every enum value that has an implementation downstream — if not, the default is silently swallowing rows. Report the enum names, the swallowed values, and the file:line of the downstream handlers that are now dead code."

Without this line, the audit subagent inspects the dispatcher (which looks clean because every value it handles has a case arm) and misses the upstream filter entirely. The audit that found the VG bug found it because the checklist named the pattern.

### 13. Subagents write+verify their work but exit before `git commit`

A distinct, common failure shape (caught in the VonixGuardian CP-1:1 Wave 2, mc-1.19.2/fabric, 2026-06-30). The subagent:
1. Read the reference files
2. Wrote the new GuardianCommands.java + GuardianSuggestions.java
3. Ran `gradle compileJava` — clean
4. **Did not run `git add` + `git commit` before exiting**

Reported back to parent as "completed" with no commit SHA in the report. Parent's post-wave `git log` showed 6 of 7 commits — one cell missing. The subagent's work was on disk and verified, just uncommitted.

**The cause is usually budget exhaustion in the verify loop** (see pitfall #2b), but it can also be the subagent confusing "task complete" with "task delivered." Either way the recovery is identical:

1. Post-wave on main thread, ALWAYS run `git status -s` before declaring the wave green. If any of the cells the wave was supposed to touch show ` M ` (modified, unstaged) or `??` (untracked) for files the wave was supposed to write, the subagent forgot to commit.
2. For each such cell, run the wave's verification step yourself (`gradle compileJava`, `cargo check`, `pytest`, etc.). If clean, commit on the subagent's behalf with a message that says so:
   ```
   feat(<cell>): <wave description>

   Subagent wrote+verified but exited before git commit. Parent committed
   the deliverables on the subagent's behalf. Verified: <command run>.
   ```
3. Push the commit immediately (per pitfall #5's push-live rule).

**Dispatch-time prevention:** tell every subagent explicitly: *"After the verification command passes, run `git add <your-files> && git commit -m '<message>' && exit`. Do NOT skip the commit step. Do NOT push (parent owns push)."* And bake in pitfall #2b's Rust-style "skip release build, skip smoke test, just code + commit" rule for compile-loop-heavy tasks.

**Why this is its own pitfall and not just #2b:** #2b is about budget exhaustion in slow-compile loops. #13 is the broader pattern that even fast-compile subagents sometimes treat "compile clean" as the goal and skip the commit. Parent post-wave `git status` is now a non-optional discipline regardless of how the wave went.

### 14. `patch` lost context — when `old_string` swallows a nearby docstring

A pure patch-tool ergonomic pitfall, distinct from sibling races. When you write a `patch` where `old_string` spans multiple constructs (e.g. a function signature + its preceding docstring + an export keyword), the replacement `new_string` must reproduce EVERYTHING you want to keep — not just the part you wanted to change.

**Real session:** wanted to add a new exported helper function ABOVE an existing one. Wrote `patch` with `old_string` = the existing function's docstring header (`/** Pure helper exported for unit tests: truncate to Discord-safe length. ... */`) and `new_string` = the new helper's full body + closing `}`. Patch succeeded mechanically — and silently dropped the existing function's docstring because `new_string` didn't include it. Compile still passed (docstrings are decoration), but the next reader lost the context comment.

**The recovery is always a follow-up patch, not a rewrite.** A second `patch` with `old_string` = the now-orphaned function declaration line and `new_string` = the restored docstring + that same declaration line. Two-line patch, 10 seconds, no risk.

**Anti-pattern:** rewriting the whole file via `write_file` to "fix" a 3-line docstring drop. You'll touch lines the patch tool already moved correctly, increasing the chance of merge surprise with anything a sibling did. Surgical patch in, surgical patch out.

**The mitigation up front:** when authoring a `patch` that's INSERTING new content adjacent to existing content, make `old_string` the minimal anchor (one or two lines you're certain are unique) and put the new content into `new_string` as `<existing anchor>\n\n<new content>` — never let `old_string` cover content you want to preserve unchanged.

### 14. Subagent finished correctly but forgot to commit — see pitfall #13; general-language variant of #2c

Same shape as #13 across any toolchain (not just Rust): N parallel subagents told to commit, some fraction exit `status=completed` with full deliverables on disk but no commit. Parent's post-wave sweep `git status --short` + rescue-commit is mandatory. Real session: VonixGuardian Wave 2 (June 2026), 7 Java subagents, 6 committed cleanly, 1 (mc-1.19.2/fabric) wrote both files, ran `compileJava` clean, exited without commit. Parent staged + committed on the subagent's behalf in 30 seconds. Cost of NOT sweeping: silent missing cell in the working tree, Wave 3 reviewer would have flagged "missing port" for work that existed but wasn't git-visible. Dispatch-time mitigation: tell subagent explicitly `git add ... && git commit -m '...' && exit` as the final step. Parent-side mitigation: always `git log --oneline <baseline-tag>..HEAD | wc -l` vs `git status --short` after every wave.

### 16. Wave-integration hazards at fan-out ≥ 5 — see `references/wave-integration-hazards.md`

Three failure modes surface reliably at N ≥ 5 subagents against one repo, all variants of #7a and #2b/#2c: (1) **shared-worktree branch-swap clobbering** — mid-edit siblings get clobbered when peers `git checkout` other branches; fix by dispatching each with `git worktree add -b <br> /tmp/<slug>-wt <base>` and work only there; (2) **`status=completed` + empty summary + zero artifacts**, distinct from #2b/#2c because NO work landed — post-wave `git branch -r | grep feature/wN-` count MUST equal N or you have silent no-ops; retry with pre-computed ground-truth in the context, never the same prompt back; (3) **parallel CHANGELOG.md `## [Unreleased]` edits** produce N-1 conflicts; pick at wave-design time (per-task fragments, or parent-only writes with subagents putting entries in commit-message `## Changelog:` blocks). Full recipes + pre-dispatch checklist in the reference. Fallback recovery: `scripts/changelog-union-merge.py`. Real session: VonixGuardian W2 2026-07-01, 6 subagents, ~45 tool calls of avoidable friction from Hazard 1 alone.

### 17. Audit-subagent reports about SIBLING work are unreliable in three specific ways — see `references/audit-subagent-noise.md`

The read-only final-audit subagent doesn't lie about its own work (it produces no artifacts). But it routinely mis-reports SIBLING artifacts via three failure modes: (1) **cache staleness** (audit reads stale CDN/browser cache and reports absence of files that exist, or presence of content that was just replaced), (2) **missing whitelist context** (audit greps for "not-brand" patterns without a list of legitimate semantic exceptions — every legit exception looks like a bug), (3) **vision-model / lint-tool noise** carried into the report as findings without domain-checking. Real session (Pheonix Router rebrand, July 2026): three claims — "streaming demo never committed," "6 residual cyan leaks," "fix the Pheonix→Phoenix misspelling" — ALL wrong on verification. Parent must verify every audit-report claim before acting: `ls`/`stat` for file-exists claims, `curl` with `?cb=$(date +%s)` for served-content claims, domain-check against intentional-exceptions list for "bug found" claims. Dispatch-time prevention: bake intentional-exceptions list + semantic-color allowlist + brand-string exceptions + cache-busting instruction into the audit subagent's `context`.

### 15. Subagent test-pass/fail self-reports are unreliable — re-run on parent thread before acting

Specific shape distinct from #4c (which is about "cargo check clean" lying when sibling subagents are still writing). This is about subagents reporting **test results** — e.g. "2 tests failing in CoreProtectFidelityTest" — that turn out to be false when the parent runs the same test suite.

**Real session (VonixGuardian Wave 1, June 2026):** parser subagent reported "2 failing tests: `cp_uNotch_t3d_aInventory`, `cp_uNotch_t5m_aInventory` — these come from the other subagent's parser changes, not mine." Parent received report, took it at face value initially, almost went to write fix-up code for the "failing" tests. Then ran the suite directly: `gradle :core:test --tests '*CoreProtectFidelityTest.cp_uNotch_t3d_aInventory'` → **PASSED**. Same for the other. Both tests were green; the subagent had read its test runner output incorrectly (or output was from a stale gradle state before its own commit landed).

**Why subagent test reports lie even when build status is honest:**
- Gradle/Maven/cargo test output across hundreds of lines, the subagent reads the wrong section
- Test output before the subagent's commit may still reflect the pre-commit state (their summary describes "what the test runner said earlier")
- Subagents have no incentive to re-run tests after every code change; their last test report often pre-dates their last write
- Some tests fail flakily and the subagent reports the flake as a permanent failure

**The fix:** before acting on ANY subagent claim about test pass/fail counts:

```bash
# Re-run the specific test(s) the subagent reported as failing
gradle :core:test --tests '*<TestClassName>.<testMethodName>' 2>&1 | tail -10
# Or whatever the project's test invocation is.

# If they pass: ignore the subagent's claim, log the discrepancy in the wave plan
# If they fail: now you have the real error to act on
```

**This is the test-result variant of "trust but verify."** Apply the same rule as #4c (`cargo check` lies) to test results: subagent reports are HINTS about where to look, not GROUND TRUTH about what to fix.

**Anti-pattern:** dispatching a follow-up fix subagent based on the first subagent's test-failure claims without re-running the tests yourself. You'll burn a subagent budget on a non-bug, and may introduce a real regression while "fixing" code that wasn't broken.

**Smell test:** any time a subagent's report says "N tests failing" and you didn't watch it happen, your next move is `<test-runner> --tests '*<failing-class>'` on the main thread. Cost: 10 seconds. Value: avoiding ghost fixes.



- **Backend coding** (Node/Python writing): `["file", "terminal"]`. Terminal lets them syntax-check (`node --check`) and chmod their own outputs.
- **Frontend coding** (HTML/CSS/JS, no build step): `["file"]` is fine BUT remember pitfall #1 — main thread must `chmod` after the wave.
- **Research / web fetching**: `["web", "browser", "terminal", "file"]`. Terminal as `curl` fallback when browser hits Cloudflare/JS-rendered sites; browser_navigate as the primary path for JS-rendered SPAs. File to write the deliverable.
- **DB seeding**: `["terminal"]` or `["terminal", "file"]`. They need to actually run psql.

## The "context contract" for subagents

Every subagent dispatch's `context` field MUST include:
- Source-of-truth file paths (where is the project root, where do they edit, where do they NOT touch)
- The user's voice/quality bar ("operator wants industry-grade", "match surrounding style", "no chatGPT-isms")
- Hard rules (no git push, no service restarts, no secrets in transcripts)
- What "done" looks like (write a report to `/tmp/subagent-<name>-report.md` with file list + line counts)

Every dispatch's `goal` field MUST be self-contained — the subagent has NO memory of your conversation. If you don't say it in the goal/context, the subagent doesn't know it.

## When a subagent says "completed" but lies

Subagent self-reports are not verification. A subagent claiming "all 25 endpoints working, smoke tests pass" tells you what it INTENDED, not what's actually on disk. Always:

1. `ls` / `stat` the files it claims to have written (size > 0, perms correct)
2. Run a real smoke (curl the endpoint, restart the service, parse the response) on the main thread
3. If the subagent's report doesn't match reality, dispatch a follow-up to fix — don't lecture, just send a corrected goal

## Files in this skill

- `references/recovery-pattern.md` — how to recover from a subagent that burned its budget without writing files
- `references/pre-wire-shared-surface.md` — the "land the shared type surface on main before dispatch" pattern. Use when a wave of N workers all need to interact with the same interface / hook chain / registry / SPI; pre-wiring dodges signature-drift collisions. Worked example: VonixGuardian v1.1.7 W3 wave landed 15 parallel workers cleanly by pre-wiring EventHook + PreLogEvent + PermissionNode in one commit before dispatch.

## Related skills

- `simplify-code` — uses 3 parallel subagents for code cleanup (different shape, similar dispatch pattern)
- `systematic-debugging` — when the smoke tests reveal a real bug like the dispatcher one, this is the framework for actually finding root cause
- `requesting-code-review` — final review pass before commit, separate from in-flight verification
- `parallel-sister-tree-edits` — when the parallel work is across N byte-identical source trees (multi-version mod templates, multi-env IaC), fan-out from the main thread is usually better than delegation. Use that skill instead.
