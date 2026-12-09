# File-backed wave status tracking (for overnight / multi-hour builds)

When dispatching parallel subagents for **hours-long** work you can't attend live — overnight builds, long audit iterations, "no shortcuts, iterate until 100%" waves — subagents crash mid-flight for reasons that have nothing to do with the code (provider HTTP 500 near final delivery, budget exhaustion, model-provider quota drift). The default recovery is "re-dispatch with the same context," which throws away every task the subagent already completed. For long waves this is catastrophic — you lose 20 minutes of code across 8 files, half of which built cleanly.

The fix is a **file-backed structured progress tracker** each subagent updates as it works, so any resume dispatch knows exactly what's already done and only requests the pending + in-flight tasks.

## The pattern

1. **Immutable plan JSON per wave** at `/root/<project>/plans/<wave>.json` — list of `{id, title}` tasks written by the PARENT before dispatch. Subagents don't invent tasks; they check them off.

2. **Small CLI the subagent calls** (`vg_wave_status.py` from the VonixGuardian overnight session is the reference implementation). Commands:
   - `init <wave> --plan-json <path> --worktree <path> --branch <branch>` — one-shot at start
   - `start <wave> <task_id> [--note "..."]`
   - `complete <wave> <task_id> [--note "..."]`
   - `skip <wave> <task_id> --reason "..."`
   - `note <wave> "<text>"` — free-form progress note on current task
   - `heartbeat <wave>` — refresh liveness (subagent calls at least every 10 min)
   - `show <wave>` — JSON dump
   - `resume-context <wave>` — HUMAN-READABLE summary of `already completed / was in-flight / still to do` for prepending to a resume dispatch prompt
   - `list` — all waves

3. **Status file schema** (one per wave):
   ```json
   {
     "wave": "W1a-fire",
     "worktree": "/tmp/vg-w1a-wt",
     "branch": "feature/v1.3.0-w1a-fire",
     "plan": [{"id":"T1","title":"...","status":"pending|in_progress|done|skipped","note":"..."}],
     "current_task_id": "T3",
     "current_note": "1.19.2 uses different mixin target, adjusting",
     "started_ts": 1234, "heartbeat_ts": 1235,
     "history": [{"ts":1234,"task_id":"T1","event":"start"}, ...]
   }
   ```
   Atomic writes only: write tmpfile + `os.rename()`. A mid-write crash never leaves a torn file.

4. **Watchdog (cron)** runs every 15 min:
   - Reads each wave's status file
   - Heartbeat older than N minutes (20 is a good default) → 🔴 CRASHED
   - All tasks done/skipped → 🟩 COMPLETE
   - Otherwise → 🟢 in-flight
   - For any 🔴, print `RESUME NEEDED: <label>` so the parent tick can re-dispatch

5. **Resume dispatch prompt shape:**
   ```
   [prepend resume-context output — "ALREADY COMPLETED: T1, T2, T3 / WAS IN-FLIGHT: T4 / STILL TO DO: T5, T6, T7, T8"]

   RESUMING after crash. Only work on pending + verify in-flight tasks.
   Continue calling vg_wave_status.py for each task.

   [full original prompt appended]
   ```
   The subagent re-reads the plan, sees which tasks are already `done`, and starts at the first `pending` or `in_progress` task. Zero rework.

6. **Store original dispatch prompts** at `/root/<project>/dispatched-prompts/<wave>.txt` before dispatching. The watchdog needs them for resume — never re-derive them from memory.

## When to use vs. skip

**Use** for:
- Wave B of a multi-wave build where each subagent has 10+ discrete tasks
- Any subagent expected to run > 15 minutes
- Overnight or unattended sessions where the user isn't watching to catch crashes
- Complex multi-file refactors where "half done" is meaningfully recoverable

**Skip** for:
- Single-task or 3-task dispatches where re-doing the whole thing is cheap
- Wave 1 discovery/audit passes where the deliverable is one markdown file
- Short-running work (<10 min) where the crash rate × recovery cost < the overhead of setting up the tracker

## Why this beats the "just re-dispatch" default

Real math from the VonixGuardian overnight session (2026-07-03):
- 5 parallel subagents, each ~30-min work, ~14 tasks each
- Provider HTTP 500 rate observed: 2 of 6 dispatches crashed near final delivery
- Without tracker: each crash = full re-dispatch = 30 min lost per crashed subagent = 60 min total per crash-wave
- With tracker: each crash = resume from ~task 8 of 14 = ~10 min lost per crash = 20 min total
- **~40 min saved per crash-wave** at the cost of ~3 min setup + subagent overhead

For a multi-hour, multi-wave overnight build, the tracker pays for itself in the first crash.

## Contract subagents MUST honor

Bake these into the dispatch context (copy verbatim into every subagent prompt):

```
MANDATORY WAVE STATUS TRACKING:
1. Initialize with:
   /root/<project>/vg_wave_status.py init <wave-id> \
     --plan-json /root/<project>/plans/<wave-id>.json \
     --worktree <your-worktree> \
     --branch <your-branch>
2. For EACH task in the plan:
   a. Call `... start <task-id>` before beginning.
   b. Do the work.
   c. Call `... complete <task-id> --note "..."` when done.
3. Call `... heartbeat <wave-id>` at least every 10 minutes.
4. If you skip a task (e.g. discovered it's not needed), use `... skip <task-id> --reason "..."`.
5. If you get stuck on a task and switch to another, `start <new>` auto-marks the old one as pending again.
```

Without these lines in the prompt, subagents will not use the tracker even when it exists.

## Common CLI-usage errors (real burns from the VonixGuardian sessions)

The reference `vg_wave_status.py` implementation has tight argparse
signatures. Two mistakes surface as cryptic errors and cost a re-try each:

1. **`init` requires `--plan-json`, `--worktree`, `--branch`** as REQUIRED
   flags, not positional. Running `init <wave> t01:foo t02:bar ...` (as
   if the tasks were positional) yields:
   ```
   error: the following arguments are required: --plan-json, --worktree, --branch
   ```
   Correct shape: build a `/tmp/<wave>-plan.json` file first, then call
   `init <wave> --plan-json /tmp/<wave>-plan.json --worktree <path> --branch <branch>`.

2. **Plan JSON schema is `[{"id": "t01", "title": "..."}]`**, not
   `[{"id": "t01", "desc": "..."}]` or `[{"id": "t01", "content": "..."}]`.
   Wrong shape fails at init time with:
   ```
   plan-json must be a list of {id, title} objects
   ```
   No forgiveness on the key name.

3. **`heartbeat <wave>` takes NO note argument.** `heartbeat <wave> "some
   text"` fails with:
   ```
   error: unrecognized arguments: some text
   ```
   Progress narration goes through `note <wave> "..."` (a separate command),
   not through `heartbeat`. `heartbeat` is purely a liveness ping.

4. **`start <wave> <task_id>` and `complete <wave> <task_id>` DO accept
   `--note "..."`** but it's optional and easy to forget the flag prefix.
   `complete <wave> <task_id> "note text"` fails as unrecognized. Use
   `--note "note text"` explicitly.

When a fresh session hits any of these errors, the fix is a shape
correction, not a tracker bug. Do not patch the CLI — patch the caller.

## Files to keep next to this reference

- `templates/vg_wave_status.py` — the reference implementation
- `templates/watchdog-cron-prompt.txt` — the cron job prompt shape that reads status files and re-dispatches crashed waves

## Related pitfalls (in the sibling references)

- `references/recovery-pattern.md` — original single-shot recovery, still applies for short waves
- `references/async-fanout-parent-progress.md` — how to keep the parent's own context clean while the tracker fills up
- `references/no-op-subagent-detection.md` — different failure mode: subagent "completes" without doing work. Tracker doesn't help there — you need the smoke-test verification pattern instead.
