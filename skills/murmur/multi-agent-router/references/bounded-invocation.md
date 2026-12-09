<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Bounded invocation

```bash
claude -p "$(< /absolute/repo/.workflow/task.md)" \
  --model <approved-id> \
  --effort max \
  --max-turns <N> \
  --allowedTools 'Read,Edit,Write,Bash' \
  --output-format json
```

### `--effort` is not optional when quality matters

The CLI exposes `--effort <level>` with `low|medium|high|xhigh|max`, and **the default is not
max**. Omitting it silently halves the reasoning depth of a run that looks identical in the
process table — same flags, same model, same duration — so a brief demanding careful audit work
gets whatever the default is and nobody notices. Always pass it explicitly:

```bash
claude --help | grep -A2 -- '--effort'
```

Wrap the whole invocation instead of re-typing flags. A missed flag is unobservable; a wrapper
that hardcodes it is not forgettable:

```bash
# cc-worker --brief brief.md --workdir /tree [--resume <sid>]
cc-worker() {
  claude-route <provider> --model <model> \
    --effort "${EFFORT:-max}" --max-turns "${TURNS:-150}" \
    --max-budget-usd "${BUDGET:-10}" \
    --permission-mode bypassPermissions \
    --allowedTools 'Read,Edit,Write,Bash,Grep,Glob' \
    --output-format json "$@"
}
```

### `--max-budget-usd` counts the WHOLE SESSION, not the invocation

The cap compares against cumulative session cost. Resuming a session that already cost `$2.64`
with `--max-budget-usd 1.50` aborts on the **first turn** with `subtype: error_max_budget_usd` —
which reads like a model failure and is actually a mis-sized cap. Size it from the resume's
reported total plus the room you want, or leave it generous while the account has headroom.

Two further traps when reading its output:

- **The figure is list price, not your bill.** A gateway/reseller can bill a fraction of the
  CLI's `total_cost_usd` (measured once at ~6.9x). Size caps from the provider's own `/v1/usage`.
- **A killed run writes no result block.** `--output-format json` emits only at exit, so a
  SIGTERM'd run leaves a zero-byte file. Read `~/.claude/projects/<slug>/<session>.jsonl` for
  live usage; sum it across resumes because `--resume` appends to the same file.

`<synthetic>` model entries in that transcript carry zero tokens and mark locally-generated
entries — filter them before concluding the model changed.

### Resume to raise effort, and make the successor audit its own draft

A default-effort run cannot be upgraded in place: kill it and `--resume` the same session id
with `--effort max`. Because the session context survives, the successor does not re-read the
repo, and the first instruction should be to **re-verify what the previous invocation already
wrote** rather than continue forward:

```text
1. git diff — read every hunk you already wrote and judge it again at this effort.
2. Check for half-applied edits: an interrupted process leaves unbalanced braces,
   orphaned references and duplicated blocks. node --check / cargo check first.
3. For every gate added: revert the fix, show the suite FAILS, restore, show it PASSES.
   A gate that passes both ways is not a gate — delete it or report you could not write one.
4. Revert anything you cannot justify; a smaller correct diff beats a larger unverified one.
```

That last point matters more than it looks: in one codebase three separate suites asserted a
*shape* instead of exercising the *path*, and each passed while shipping a broken feature.

Use `Read` only for a review. Under root, do not use permission-bypass flags; grant a granular allowlist. Do not ask the worker to commit, push, deploy, publish, restart services, alter credentials, or enable billing unless a separate authority explicitly covers that effect.
