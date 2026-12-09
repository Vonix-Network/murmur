# Grok CLI headless and resident task lifecycles

Use when selecting the direct CLI frontend for an implementation task. Verify the installed version, catalog, parser and a real scoped tool action; local help alone does not establish backend option support.

## 1. Preserve existing work

Record the exact repository, source/tree, owned paths, session ID and durable output directory. Preserve partial edits and failed logs. Reconcile the exact owned CLI and its tasks before starting another writer; never restore/reset source merely to resume a conversation.

## 2. Choose the execution lifecycle

- **Bounded headless assignment:** `--prompt-file` with an appropriate permission mode can execute multiple tool rounds before returning. Do not infer a one-model-turn limit from single-turn prompt terminology or a narration-only exit. Inspect tool events, result/stop reason and permission handling.
- **Long builds with background follow-ups:** use the resident interactive frontend under a private PTY. A separate headless background-drain deadline can stop unfinished tasks after the model finishes its response; earlier successful tools do not establish completion.

For current headless invocation and exact-sentinel/output-path probes, load `skill_view(name='grok-build', file_path='references/headless-dispatch.md')` instead of maintaining a divergent recipe here.

## 3. Resume without a desktop window

```text
grok --resume <exact-session-id> --cwd <existing-pinned-worktree>
  -m <owner-selected-model-from-live-catalog>
  --reasoning-effort <owner-selected-effort>
  --permission-mode bypassPermissions --always-approve
  --no-subagents --disable-web-search --minimal --no-alt-screen
  "<compact continuation, actual failed gates, exact output paths>"
```

Use a positional prompt; omit `--single`, `-p`, `--prompt-file` and headless output flags. An owned `pty.fork` supervisor provides the controlling terminal and captures output without opening anything on the owner's display. Prove a harmless file-tool action in this frontend before substantive work. Keep the complete brief on disk and preserve session/route/source identity.

Do not impose arbitrary long-worker timeouts or per-lane token cutoffs when the owner removed them. Distinguish the background-drain failure from provider quota; do not assume zero means unlimited or silently substitute a model/provider.

## 4. Observe actual execution

Check file reads/edits, compiled source and executed test logs. A spinner can generate large PTY logs without doing work. Conversely, buffered final output alone is not a hang. Use scoped user-requested status checks and completion notifications, not repeated model-driven polling.

Require all needed background jobs to finish before the worker announces candidate readiness. A resident process may stay alive awaiting input after completion. Use the durable result, source/artifact identity and actual task disposition—not broad process-name matching or process exit alone. Stable source alone does not establish that a build has finished.

## 5. Deliver owner corrections to the real session

Editing a brief does not change a running turn's cached instructions. Use supported live steering and verify consumption. Otherwise preserve source, quiesce only the exact owned writer, issue a successor packet and resume the same CLI session with the delta. Never overlap writers. A process in state `Z` is dead awaiting reap, not an active CLI; still reconcile descendants and source stability before replacement.

Workers return candidates only. Parent source-bound checks, the assigned independent reviewer and effect authority remain separate.
