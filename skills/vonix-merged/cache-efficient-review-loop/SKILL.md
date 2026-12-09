---
name: cache-efficient-review-loop
description: Run repeating review→patch waves on any project with parent fixes on main and parallel subagents reviewing, optimized for prompt-cache hit rate and low token usage. Use when repeating audit→fix cycles, seeking release readiness, or reviewing until no issues remain.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: software-development
---

<!-- provenance: hermes-oro:software-development/cache-efficient-review-loop sha256:f2f2e358fd7811de; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: when_to_use -->
# Cache-Efficient Review Loop

A durable pattern for "keep reviewing and patching until the bots find nothing." The parent owns all edits + verification on the main thread; disposable subagents do read-only review in parallel and write ranked reports to disk. The trick is structuring the loop so each wave maximizes prompt-cache reuse and minimizes tokens that re-enter the parent context.

## Proportionality guard

This is an exception workflow, not the default for ordinary coding. Default to inspect → implement → named checks → one targeted review → one repair for concrete defects → final verification. Run another wave only when the first review found material defects that were repaired, the owner or a named contract requires convergence, or independent verification identifies a concrete blocker. Do not start another wave solely to search for more P3 polish.

## Why cache/token cost explodes in naive review loops

Prompt-cache keys on **exact prefix stability**; the first divergent byte dumps the cached tail. A review loop naively run will thrash cache because:

1. **Subagent reports land as huge blobs in the parent transcript** — every ranked report (often thousands of tokens) becomes permanent context that shifts everything after it → downstream cache misses on every later turn.
2. **Reviewers re-read the whole codebase each wave** — you pay full input tokens per reviewer, per wave, forever.
3. **Interleaving review-dispatch with fixing** puts unpredictable blobs mid-reasoning, invalidating cache for the fix work.
4. **Per-file commit/deploy chatter** (long build logs, git output) accumulates in the tail.

## The pattern (7 rules)

### Rule 1 — Reports go to DISK, not the transcript
Every reviewer MUST write its findings to a file (`/tmp/review-<area>.md`), and its *returned summary must be tiny* (a one-line status + the report path + top-3 severities). Put this in the goal explicitly: **"Write the ranked report to /tmp/review-X.md. Your returned message must be under 60 words: just the path and the count of P0/P1 findings."** The parent then `read_file`s only the reports it will act on, and reads them with offset/limit if large. This keeps multi-KB findings out of the cached prefix.

### Rule 2 — Dispatch the whole wave in ONE `delegate_task` call
Batch all N reviewers (disjoint areas) into a single `delegate_task` with a `tasks` array. Their results land contiguously as one message instead of N scattered blobs, so cache invalidation is a single contiguous event, not N.

### Rule 3 — Separate REVIEW turns from FIX turns
Never interleave dispatching reviewers with applying fixes in the same reasoning thread. Sequence per wave:
  1. **Dispatch** wave (one call) → continue other prep while it runs.
  2. When reports land, **read + triage** them in one turn (summarize findings as a compact checklist in your reply text — this becomes the durable artifact, not the raw reports).
  3. **Fix** P0/P1 on the main thread across the next turns.
  4. **Verify** (typecheck/tests/build), commit, deploy.
  5. **Re-dispatch** only after a clean checkpoint.
This keeps each phase's cache prefix stable.

### Rule 4 — Give reviewers a CHANGED-FILES scope after wave 1
Wave 1 reviews everything. Waves 2+ should scope reviewers to **only what changed since the last wave** plus their area, so they don't re-read (and re-bill) the whole tree. Pass the diff surface in `context`:
  `git diff --name-only <last-wave-tag>..HEAD` → feed that list into each reviewer's context with "focus your re-review on these changed files; assume unchanged files still pass."
Tag each wave checkpoint (`git tag review-wave-N`) so the next diff is trivial.

### Rule 5 — Compact triage, not raw findings, enters your context
When reports land, immediately distill them into a single ranked checklist in your own reply (P0→P3, `file:line`, one-line fix each). Reason from THAT going forward. Do not quote the raw reports back into the conversation. If you need a finding's detail again, `read_file` the specific report with a tight offset.

### Rule 6 — Batch memory/todo edits to wave boundaries
Update the todo list (and any memory) ONCE per wave at the checkpoint, not per-fix. Each mid-wave todo mutation rewrites the injected block and dumps cache. Plan the wave's items, tick them as a batch when the wave closes.

### Rule 7 — Keep tool output lean during fixes
Prefer `patch` (returns a small diff) over rewriting whole files; prefer `read_file` offset/limit over full reads; pipe long build/test logs through `tail`/`grep` so only the verdict enters context. Long git/npm/cargo dumps in the tail are pure cache tax.

## Loop skeleton

```
tag review-wave-0 (baseline)
repeat:
  wave N:
    1. one delegate_task(tasks=[reviewer per disjoint area])
       - each: read-only, write /tmp/review-<area>.md, return <60 words
       - waves 2+: context includes `git diff --name-only review-wave-(N-1)..HEAD`
    2. read_file the reports → distill ONE ranked checklist in reply
    3. fix P0/P1 on main thread (patch, tight reads)
    4. verify (tsc/tests/build via tail'd output) → commit → deploy
    5. git tag review-wave-N ; batch-update todo once
  until: reviewers return zero actionable P0/P1/P2 across all areas
```

## Termination
Stop when a full wave returns no actionable P0/P1/P2 findings (P3/nice-to-haves are optional polish, not blockers). Report the clean wave to the user with the tag range so they can see the audit trail. If reviewers keep surfacing only NEW P3s, you're in diminishing returns — surface that and let the user decide.

## Reviewer-provider fallback
Subagent delegation can fail (provider auth/credits) — an early batch may return instant errors with no reports. ALWAYS verify delegation works with a tiny connectivity probe first (one reviewer, read one file, report two facts, <60 words). If it fails, fall back to doing the audit yourself on the main thread methodically (still write findings to a disk doc so the loop artifact exists), and retry the fleet each wave in case the provider recovers.

## VERIFY EACH REPORT FILE EXISTS before triaging (a "completed" reviewer can produce NOTHING)
Distinct from the instant provider-auth failure: a reviewer can return `status=completed` yet write NO report file — it silently timed out, errored late, or drifted off-task, and the BATCH still looks successful. Before you read/triage, `ls -la` / `wc -l` EACH expected `/tmp/review-<area>.md`; treat a missing/empty file as a FAILED reviewer for that area (cover it yourself on the main thread + re-dispatch just that one next wave), NOT as "no findings". Observed this session: a 3-reviewer batch returned complete but one wrote no file at all — trusting batch status would have left that whole area unreviewed. Never infer "clean" from a missing report.

## Docs / design-study are ideal delegation payloads (read-heavy, tiny return)
The same disk-write + tiny-return discipline makes DOC-WRITING and DESIGN-REFERENCE-STUDY perfect subagent tasks, not just code review: the subagent reads the whole codebase (or browses N reference sites with browser tools) — expensive input you never want in the parent context — and returns only file paths + line counts + a 4-6 bullet TL;DR. Instruct: "write to <path>; report back ONLY the absolute path, line count, and a short TL;DR so the main agent can act without re-reading." Frees the parent thread to keep fixing while the heavy read/browse happens elsewhere.

## Verify the DEPLOY actually shipped your build (stale-artifact trap)
After a fix, don't trust "restart succeeded" — verify the running service serves the NEW behavior (curl the live endpoint / re-check the value you changed). A deploy/restage script copies a specific build artifact; if you built a DIFFERENT profile than it copies, the restart silently redeploys the OLD binary. Observed this session: edited Rust pricing constants, ran `cargo build --release`, restaged, and the live API STILL returned the old rates — because the restage script installs from `target/debug/`, not `target/release/`. The `cargo build` (debug) that a later `cargo test` produced was the one that actually shipped once I rebuilt debug. Lesson: read the deploy script to learn WHICH artifact path it copies (`target/debug` vs `target/release`, `.next/standalone` vs a stale `.next`), build THAT profile, and confirm the change is live with a real request — never conclude "deployed" from an exit-0 restart alone.

## Verification / proof it worked
- Each wave's commit + `review-wave-N` tag = the audit trail.
- Cache proxy: waves should feel progressively cheaper/faster because (a) reports never bloat the prefix and (b) scoped re-reviews shrink reviewer input. If a later wave feels as expensive as wave 1, a raw report probably leaked into context — check that reviewers actually wrote to disk and returned tiny summaries.

## Pitfalls
- **Reviewer dumps its whole report as the return message** → the #1 cache killer. Enforce the <60-word return + disk-write in the goal text.
- **Re-reviewing the full tree every wave** → pass the changed-files diff after wave 1.
- **Fixing while a dispatch is mid-flight in the same thread** → separate phases.
- **Ticking todos one-by-one** → batch to wave boundaries.
- **Trusting subagent "fixed"/"passed" self-reports** → the parent re-verifies (tsc/tests/build) before committing; subagents are review-only.
- **No git tags** → you lose the cheap changed-files scoping and the audit trail.
