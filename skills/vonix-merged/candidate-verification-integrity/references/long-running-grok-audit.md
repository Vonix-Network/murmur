# Long-running Grok performance/concurrency audit

Use this reference for a read-only R3/R4 whole-codebase audit covering response time, concurrency, server-thread work, queues, database contention, or player impact. The worker is candidate-only; Hermes owns pins and acceptance.

## Contract

Run exactly one staged chain:

```text
pinned source
  -> Grok 4.6 candidate audit (xhigh, 200000 context)
  -> one independent exact SOL review
  -> same Grok session-lineage synthesis
```

Do not run overlapping Sol reviews. Do not implement fixes, publish, deploy, touch live servers/databases, or make performance claims during the audit. Static findings are observations or hypotheses until matched repeated runtime measurements exist.

## Preflight and route proof

1. Load the smallest applicable risk/orchestration and model-routing procedures.
2. Freeze an immutable source pin: repository root, branch/HEAD/tree, dirty-tree policy, scope, requirements, report paths, verifier class, and effect authority. Hash the canonical pin without exposing credentials.
3. Inspect live Grok CLI help and model inventory. Read configuration structurally and print only relevant metadata. Confirm the selected entries contain:
   - exact model `grok-4.6`;
   - reasoning effort `xhigh`;
   - context window `200000`;
   - a compaction threshold below the context boundary.
4. Run a bounded exact-route probe before the expensive audit. A successful probe must return a known marker, not merely exit `0`:

```bash
grok -p 'Reply with exactly: GROK_XHIGH_ROUTE_OK' \
  -m grok-4.6 --reasoning-effort xhigh --cwd /tmp --max-turns 1 \
  --permission-mode plan --no-subagents --disable-web-search \
  --output-format plain --no-alt-screen
```

Use the actual executable name `grok` (the spelling above is illustrative only); never print environment or credential values. After the real session starts, repeat the configuration/status check and record the effective context guard, session ID, model, and effort.

## Prompt and multi-turn dispatch

The audit prompt must be self-contained and require:

- exact pinned candidate verification before source inspection;
- read-only operation and no network/live-system access;
- whole-codebase plus every supported loader cell;
- server-thread paths, executor/queue bounds, locks/semaphores, JDBC, lookup/rollback/purge/fill/explosion behavior, shutdown/cancellation, API callers, and loader parity;
- source evidence with path/line ranges;
- separate `observed fact`, `static inference`, and `runtime hypothesis` labels;
- candidate fixes with semantic, ordering, permission, NBT/API, durability, and back-pressure risks;
- deterministic tests and required runtime gates;
- explicit unknowns and a no-effects statement.

Important CLI pitfall: `-p/--single` and plan-mode invocations can return only an orientation/progress sentence and exit `0`. An empty or one-line report is not an audit and must not be sent to Sol. Preserve the exact session ID and continue the same lineage with the documented multi-turn prompt-file path:

```bash
timeout 1800s grok --resume SESSION_ID \
  --prompt-file /path/to/continuation.md \
  -m grok-4.6 --reasoning-effort xhigh --cwd /path/to/pinned/worktree \
  --max-turns 100 --permission-mode auto --always-approve \
  --disallowed-tools Agent --no-subagents --disable-web-search \
  --output-format plain --no-alt-screen \
  > /path/to/durable-report.md 2> /path/to/dispatch.log
```

The continuation must tell Grok that the prior turn was orientation-only and require it to inspect the pinned source and write the complete final report. Keep the prompt read-only. If the CLI supports explicit write/edit deny rules, use them; otherwise use a disposable or pinned worktree, prohibit writes in the prompt, and perform a post-run clean-status gate. `--always-approve` is acceptable only for this bounded read-only candidate contract; it is not effect authority.

Use an external timeout and a durable output path. Do not poll in a tight loop. On completion, inspect the report itself, not only the process log. Require substantive sections, stable issue IDs, source citations, and a no-effects statement. A `GROK_*_EXIT=0` marker alone is no verdict.

## Independent SOL review

Do not pass an empty, partial, or unverified Grok report to Sol. Freeze the Grok report, compute its external SHA-256, and dispatch exactly one independent read-only review through the locked route:

```bash
codex exec -m openai/gpt-5.6-sol \
  -c model_provider=routera -s read-only --ephemeral \
  --skip-git-repo-check -o /path/to/sol-report.md \
  < /path/to/sol-prompt.md
```

The Sol prompt must require the verifier to:

1. verify the source pin, clean status, report hash, and two stability snapshots before reading worker conclusions;
2. prepare an independent check plan;
3. classify every worker issue as `SUPPORTED`, `PARTIAL`, `REJECTED`, or `UNVERIFIED` with fresh source evidence;
4. find missed correctness, durability, queue, fairness, lifecycle, loader-parity, and API-boundary issues;
5. preserve CoreProtect-visible behavior, permissions, rollback ordering, NBT/API fidelity, fail-closed caps, and audit durability;
6. require matched runtime evidence for performance claims;
7. state no effects were performed.

Read back the transcript/header and final report. Confirm exact model `openai/gpt-5.6-sol`, provider `routera`, read-only sandbox, exact pin, complete verdict, and report hash. A `REJECT_RECOMMENDATIONS` verdict means the worker packet is not implementation-ready; it does not mean every observation is false. Carry forward supported observations and corrected fixes, while rejecting unsafe or speculative changes.

## Same-lineage synthesis

Only after the complete independent Sol report is frozen and hashed, resume the original Grok session with a short prompt-file that names the Sol report path/hash and requires reconciliation. Do not start a second independent Grok audit. Require the synthesis to:

- preserve exact model/effort/session lineage and candidate pin;
- incorporate every Sol disposition and missed issue;
- remove unsupported hotspot rankings and “main cause” language;
- distinguish correctness/durability work from profiling-only tuning;
- give implementation waves with dependencies and semantic/runtime gates;
- list existing protections and invariants;
- state all unproven runtime claims;
- include a Sol-reconciliation section and no-effects statement.

Any source, scope, route, or material report change creates a successor pin and invalidates earlier evidence.

## Artifact and acceptance closure

Persist the candidate audit, Sol report, final synthesis, and a secret-free route/config verification record under an explicitly scoped ignored workflow directory or other owner-approved evidence root. Record SHA-256, exact paths, model/provider, effort, context guard, session lineage, pin/HEAD, and status. Read back each artifact and validate required markers.

Final verification must show:

- release/source worktree clean and still at the pinned HEAD;
- report hashes match the frozen inputs;
- final synthesis includes the corrected issue list and runtime limitations;
- no source/build/generated acceptance artifact was changed unintentionally;
- no external effect authority was exercised.

Do not call the candidate accepted, shipped, faster, or no-lag. A later repair requires a new candidate, fresh deterministic gates, and a new independent verifier.

## Reusable lessons

- A working route probe proves route reachability, not whole-codebase completion.
- A long report with confident language is still worker material until independently checked.
- Same-lineage synthesis is useful for context but never independent verification.
- Static audit can expose real correctness and durability defects even when performance impact is unmeasured; rank those separately from profiling-first hypotheses.
- Changelog, structural tests, and source behavior must be reconciled together; editing documentation alone does not close a behavior contradiction.
