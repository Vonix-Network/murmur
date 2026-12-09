# External-worker continuation and configurable Grok bridge review

## Reusable recovery recipe

1. Inspect the worker's durable output, required result path, and process state.
2. If output is only an initial progress/inspection message, do not accept it.
3. Locate the exact worker session/lineage from the dispatch record or CLI session store.
4. Export/search the session and inspect event history for cancelled permissions, cancelled tool calls, interrupted turns, or a normal exit before the requested phase.
5. Resume the exact lineage, preserving workspace, model, provider/route, risk, data class, and scope. Use a short successor instruction naming the unfinished phase; do not cold-start or ask the worker to merely summarize.
6. If the worker still stops at a permission boundary, pass the approved bounded permission mode through the invocation. Never use that as permission to widen workspace/effects.
7. Require filesystem read-back of every changed path, the structured result artifact, and the review report. Treat exit status and worker prose as candidate data only.
8. Run parent-owned syntax, tests, config parsing, live flag checks, and negative safety cases. Keep candidate completion separate from gateway reload, activation, acceptance, and owner effect authority.

## Configurable subscription bridge matrix

For a Grok Build CLI bridge, pin exact model `grok-4.6` and route `authenticated_subscription_cli`. Verify the live CLI help before emitting flags. Safe bounded options include:

- web search/web fetch: opt-in, default off;
- subagents: opt-in, default off, with an explicit deny token such as `Agent` when off;
- reasoning effort: bounded allowlist;
- max turns and timeout: strict caps; reject over-cap values rather than silently clamping;
- permission mode: candidate-safe modes only; reject `acceptEdits`, `auto`, `dontAsk`, `bypassPermissions`, and `--always-approve` when the bridge is not effect-authorized;
- tool allow/deny and permission-rule lists: validate tokens and bound list size;
- plan mode and worktrees: explicit per-call control, with live headless semantics recorded honestly;
- named research/build/ultracode profiles: profile defaults plus bounded overrides.

Reject model/provider overrides, unknown options/profiles, protected data, R3/R4 risk, forbidden effects, missing workspace, and unsafe commands. Use argv lists with `shell=False`; put long prompts in a restrictive temporary file rather than process arguments; redact provider output before returning it. Ultracode is an Hermes orchestration contract requiring explicit scope, disjoint ownership, parent integration, fresh gates, and candidate-only output—it is not created by a CLI switch.

## Verification checklist

- [ ] exact session was resumed after any incomplete turn;
- [ ] exact model and route were re-proven;
- [ ] result artifact exists, parses, and names candidate-only status;
- [ ] changed paths and review report were read back;
- [ ] syntax and focused deterministic tests pass;
- [ ] emitted flags are present in current CLI help;
- [ ] negative cases reject unsafe model/provider/permission/effect/risk/data inputs;
- [ ] gateway was not implicitly restarted and activation is reported separately.
