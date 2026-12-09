# Completion watchers for long-running background work

Use when the owner asks to be told when a long build, wave, or worker set finishes. The watcher must be **silent while work is in progress** and emit **exactly once** at the end.

## Design principle

Gate on the **artifact on disk**, not on process state. Process state is unreliable in both directions:

- A CLI coding agent can write its durable artifacts and then **stay resident**. Waiting for it to exit waits forever on work that already finished.
- Unrelated long-lived processes on a shared host match a loose pattern forever.
- The orchestrator's own shells match a path-scoped pattern, because the scope string appears in the command line it typed.

## Gate chain

1. **Marker exists** — a result file the worker writes (e.g. `evidence/BUILD-COMPLETE.json`). Try an ordered list of terminal markers (complete / blocked / failed) and report which one fired.
2. **Quiescence** — the marker must be at least a few minutes old. A still-writing worker can leave a partial file; this window makes the report reflect settled state.
3. **Dedupe** — record the reported marker path in a state file and suppress any repeat. Without this, an every-5-minute schedule re-sends the same completion forever.

Emit a small, **byte-stable** block (no timestamps that change run to run in the part a scheduler hashes, or accept that a changing timestamp defeats output-hash suppression). Include the marker path, parsed status, and a UTC timestamp.

## Wiring it to a scheduler

Register as a no-agent scheduled job so the script *is* the job and its stdout is delivered verbatim — this is the classic watchdog shape and avoids spending an LLM turn per tick:

```bash
hermes cron create 'every 5m' --no-agent --script <watcher>.sh --name '<job>' --deliver discord
```

`--no-agent` runs the script on schedule and delivers its stdout directly; **empty stdout means silent**. Place the script under `~/.hermes/scripts/`. Set `--failure-deliver` so a watcher crash is visible rather than silently indistinguishable from "still running".

## Verify every state before trusting it

Test the four states explicitly — a watcher that is silent in all of them looks identical to a working one until the day it matters:

| State | Setup | Expect |
|---|---|---|
| In progress | no marker | silent |
| Settling | marker just written | silent |
| Finished | marker aged past the window | **emits once** |
| Repeat tick | run again immediately | silent |

Run the finished-state test by touching the marker's mtime backwards (`touch -d '10 minutes ago'`) rather than waiting.

## Agent-liveness watcher (fleets, not single builds)

A distinct sibling of the completion watcher. The owner asks for periodic status so that **no
worker is silently lost** across a long fan-out — not for a single terminal report. Reuse the same
no-agent wiring, but emit on **change** rather than once.

Track per agent: id, elapsed, transcript byte size, and **seconds since last write**. Two signals
matter:

- **STALLED** — transcript has not grown for longer than the silence window. A worker can be alive
  and producing nothing; only byte-growth distinguishes progress from a hang.
- **GROK/CLI presence** — scope by the process **working directory** (`readlink /proc/<pid>/cwd`),
  not the command line (see pitfalls).

Suppress output with a **state signature** (counts plus the set of landed results). Emit only when
the signature changes, so a quiet fleet stays quiet while a change — a new result, a new stall, a
worker appearing or vanishing — is reported immediately.

### Scope the history window or the watcher cries wolf

A liveness watcher that scans all historical delegation transcripts will report every **finished**
job as stalled. Bound the window twice: ignore delegations whose newest transcript write is older
than a `finished_after` cutoff (about 45 minutes is a working default), and require the silence
window to exceed a normal think-and-write gap. A delegation that completed long ago stops writing
by definition — that is finished, not lost.

## Pitfalls

- **A watcher that can never fire is indistinguishable from one waiting.** If a test does not emit when it should, `bash -x` the script and print each gate's value instead of assuming the schedule is wrong. In this session the first two designs were permanently silent and only the instrumented run revealed it.
- **Do not background `nohup cmd > dir/log 2>&1 &` before `dir` exists.** The redirect fails and the worker exits instantly with no log and no error. `mkdir -p` the log directory first.
- **Do not claim a batch is dispatched from the launch command.** Enumerate the live processes and confirm each has a non-empty log; a batch that silently lost members otherwise looks like a healthy running batch.
- **Report the terminal state once and stop.** Do not convert the watcher into a progress pinger unless the owner asked for progress updates.
- **Match workers by cwd, not by command line.** A CLI agent may re-exec and drop the original
  prompt text from `/proc/<pid>/cmdline`, so a cmdline substring match reports `0 alive` while the
  worker is running and writing. `readlink /proc/<pid>/cwd` is stable and unambiguous.
- **Do not reason about billing from the orchestrator's own health.** The orchestrator answering
  proves only the orchestrator's route is funded. A fleet can be fully dead on another route while
  the session looks perfectly healthy; read a worker's own log before diagnosing a shared cause.
- **Check each worker's individual log, not the batch's exit status.** A fan-out launched with one
  uniform mechanism dies uniformly — an exhausted subscription or wrong route kills every member in
  seconds. The provider error in each log (`402`, quota, entitlement) is the signal to change
  mechanism; the launch shell exiting `0` says nothing.
