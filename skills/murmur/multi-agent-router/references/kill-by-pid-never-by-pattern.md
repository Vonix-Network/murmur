<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Kill by PID, never by pattern

`pkill -f <pattern>` matches the shell running it and kills itself (exit `-15`), so the
cleanup that followed never runs and the worker survives:

```bash
ps -eo pid,args | grep '[B]RIEF-NAME' | awk '{print $1}'   # bracket trick avoids self-match
# separate call: kill -9 <pid> [<pid> …]
```

After a kill, count the survivors rather than assuming success, and check whether it wrote
anything before dying — a worker that produced no files is a clean re-dispatch; one mid-write
needs its partial artifact preserved.

### Native Messages UI-worker preflight

Use when delegating screenshot-led UI implementation through an Anthropic-compatible provider.

- Distinguish the model, provider, API protocol and agent harness in reports. A custom Messages tool loop is not Claude Code, even when both use Claude models.
- Probe the exact model on the exact protocol with an actual image and a separate tool-use request before dispatch. Text success does not establish vision or tool support; a catalog entry does not establish subscription entitlement. Never activate PAYG or change billing to repair a denied route without separate owner authority.
- Check final text and stop reason before calling a review complete. An HTTP200 with null content and a token-limit stop is a failed/incomplete review, even if usage is nonzero. Internal reasoning is not the requested report.
- Respect an owner's removal of artificial response caps. Native Anthropic Messages requires max_tokens; distinguish that required protocol field from an arbitrary task cap. Resolve the model's supported maximum from the live provider rather than guessing, and do not silently substitute a short visual-only brief or low-reasoning setting for a requested full review.
- Neither Chat Completions request IDs nor native Messages IDs establish resumable server sessions. Durable continuation requires replayable conversation/tool-result history plus implemented restart logic that accepts the exact partially edited candidate. A history file alone is not recovery.
- Before changing effort or relaunching, preserve the last complete checkpoint, reconcile every tool-use ID with its result, inspect the live candidate, and ensure only one implementation lineage can write. Retain the original transcript and use separate attempt records; update the active-run pointer so status readers do not keep reporting a superseded ledger.
- Handle `max_tokens` as an incomplete response, not task completion. Preserve the returned payload privately, do not execute potentially truncated tool arguments, and continue from complete history with one small tool action instead of a monolithic rewrite. Bound repeated truncations and escalate rather than loop indefinitely. Checkpoint completed tool results before another request so recovery cannot silently replay already-executed edits.
- Exercise truncation handling with synthetic fixtures before relying on it: verify the first truncated response takes the continuation branch, incomplete tools never execute, prior user/tool context remains intact, and the repeat threshold stops. Label this a control-flow test, not proof that the live provider resumed successfully.
- Distinguish provider-unavailable errors from response truncation in status reports. Record pending/retrying/blocked accurately; do not claim the model is editing merely because a retry controller is alive.
- Pin the baseline inventory before an exact-count additive design task. Record existing indices/IDs, names, default and target total; do not let the implementer's own count define acceptance. Preserve legacy numeric references when introducing stable textual IDs.
- Match browser-tool affordances to the implementation contract before launching. Fixed overview screenshots alone cannot prove every new design, intermediate responsive widths, state rendering, focus behavior or persistence. Provide bounded named capture sets instead of arbitrary shell/browser-driver execution.
- Assert that settings actually opened before labeling a screenshot as settings. A missing selector with optional chaining can otherwise produce a successful but false evidence label. Preserve a narrow DOM/test-hook contract or update the harness explicitly.
- For compile-embedded UI assets, bind successful builds to asset hashes and the binary hash. Refuse stale captures after edits; binary existence or modification time alone does not establish the rendered candidate.
- Keep parent-owned pins, launch gates, build stamps, capture drivers and execution ledgers outside worker write permissions. A prose-only response with no real edits/tool execution is not an implementation candidate.

### Cache and lifecycle operations
