<!-- part of the murmur merged skill 'multi-agent-router' (cluster OC13); extracted verbatim from the merged body for on-demand loading -->

## Resume

```bash
codex -C /absolute/repo -s workspace-write exec resume --last -m openai/gpt-5.6-<role> "Delta brief: ..."
```

Resume only same-lineage work after verifying the current `codex --help` and `codex exec resume --help` flags. Retain the exact candidate pin, workspace, model, route, and sandbox boundary. Issue a successor pin after material changes.

Codex CLI options are not uniformly accepted across subcommands. Global options such as `-C`, `-s`, and `--add-dir` belong BEFORE `exec resume`; `exec resume` may reject them when placed after the subcommand. Conversely, options documented only by `exec resume` must remain after it. Use the live help output as the authority rather than copying flags between `exec` and `exec resume`.

Verified resume shape on Codex 0.172:

```bash
codex -C /absolute/repo -s workspace-write \
  -c sandbox_workspace_write.network_access=false \
  exec resume <exact-session-uuid> -m gpt-6.2-sol -o /absolute/final.txt - \
  < /absolute/delta-brief.txt
```

Explicitly re-bind the exact owned output and scratch directories with global `--add-dir`; successful thread resume does not prove old additional write roots survived. A resumed worker may otherwise finish tests but be unable to write its original RESULT.json. Prove a real write in the scoped directory, never grant an entire credential-bearing home as a workaround.

`codex queue --thread <exact-uuid> --message <text>` is a verified native queued-message operation on this client. A returned queue identifier proves admission only, not consumption by an active turn; verify the resulting execution before reporting a live steer as delivered.

For a mid-run scope expansion or redirect, queue the delta to the exact active thread so the same implementation lineage and dirty edits survive. Include a unique marker in the delta, then verify that marker appears in the live transcript before claiming consumption. Re-read `git status` and the candidate identity after queuing because the worker may already have modified the tree. If the turn ended before consuming the queue, resume the exact thread with the delta rather than starting a fresh worker. Treat the broadened scope as a successor candidate: rerun the full gate set and obtain fresh independent review against the final exact commit/tree.

When the owner broadens a delegated scope, write the replacement brief as an explicit supersession of the earlier narrow scope. Enumerate the newly included product areas, require the worker to continue existing dirty edits, and name prior open issues to address. Do not let the original bounded brief remain the operative scope merely because the worker started under it.
