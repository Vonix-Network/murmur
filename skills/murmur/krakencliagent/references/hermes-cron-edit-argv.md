# `hermes cron edit --schedule` argv shape — the one-shot footgun

## TL;DR

Bare durations (`'47m'`, `'2h'`, `'30s'`) are parsed as **one-shot `once`-kind schedules**, not intervals. After one fire the job flips to `state=completed, enabled=False`, silently. The ONLY way to set an interval reschedule via the CLI is the `every ` prefix.

## What's safe

| Argv | Parsed as | Behavior |
|---|---|---|
| `--schedule 'every 15m'` | `{kind: 'interval', minutes: 15}` | Fires every 15m forever ✅ |
| `--schedule 'every 2h'` | `{kind: 'interval', minutes: 120}` | Fires every 2h forever ✅ |
| `--schedule '5 0 * * *'` | `{kind: 'cron', expr: '5 0 * * *'}` | Cron expression — daily at 00:05 UTC ✅ |
| `--schedule '2026-07-01T12:00:00'` | `{kind: 'once', run_at: ...}` | True one-shot at the given timestamp ✅ |

## What kills the cron silently

| Argv | Parsed as | Behavior |
|---|---|---|
| `--schedule '47m'` | `{kind: 'once', run_at: now + 47m, display: 'once in 47m'}` | Fires once at `now + 47m`, then `enabled=False, state=completed` ❌ |
| `--schedule '2h'` | Same shape | Same ❌ |
| `--schedule '15m'` | Same shape | Same ❌ |

The display string `'once in Nm'` is the tell. Anything that says `once in ...` will dead-end after one run.

## Why this is dangerous in autonomous loops

Any code path where a brain, planner, or self-scheduling adapter constructs the `--schedule` argv from a number is at risk. The brain emits `next_wake_minutes: 47`, the adapter naively formats `f"{n}m"`, and the cron is dead after one cycle. The brain doesn't know — it returns control, archive happens, no exception is raised. The next tick request piles up in `state/tick_requests/` with no consumer.

The session that wired `agent/self_scheduler.py` for the trader shipped this exact bug. Symptom: 30+ minutes of silence after a heartbeat tick. Diagnosis: `python3 -c "import json; print(json.load(open('/root/.hermes/cron/jobs.json'))['jobs'][0]['schedule'])"` → `{'kind': 'once', 'run_at': '...', 'display': 'once in 75m'}`. Fix: `hermes cron edit <job_id> --schedule 'every 15m'`.

## The hard rule for any `--schedule` argv builder

```python
# ALWAYS use the `every ` prefix for interval reschedules
argv = [HERMES_BIN, "cron", "edit", jid, "--schedule", f"every {minutes}m"]
#                                                      ^^^^^^^^^^^^^^^^^^^^
#                                                      NEVER bare f"{minutes}m"
```

Unit test the argv shape, don't just test the integer clamp:

```python
def test_argv_shape(self, monkeypatch):
    captured_argv = []
    async def _fake_exec(*args, **kw):
        captured_argv.extend(args); return _FakeProc(rc=0)
    monkeypatch.setattr(asyncio, "create_subprocess_exec", _fake_exec)
    asyncio.run(reschedule(60, job_id="custom-job"))
    assert captured_argv[-1] == "every 60m"   # not "60m"
```

The argv-shape test caught nothing in the trader session because it was wrong — it asserted `"60m"` instead of `"every 60m"`. **A test that ratifies the bug is worse than no test.** When writing argv-shape tests, paste the exact string a working CLI invocation produces and assert against THAT, not the bug.

## Recovery procedure when a job has been killed by this footgun

1. **Verify the diagnosis.** Look at `~/.hermes/cron/jobs.json` for the job and confirm `schedule.kind == 'once'` AND `enabled == False`.
2. **Restore the interval.** `hermes cron edit <job_id> --schedule 'every 15m'` (or whatever the intended interval was). This also re-enables the job as a side effect of switching back to interval-kind.
3. **Check the queue.** `ls state/tick_requests/*.json` to see what piled up. The brain didn't process these while the cron was dead.
4. **Process the queue.** `hermes cron run <job_id>` to fire the next tick immediately, then let the interval take over.
5. **Patch the adapter that emitted the bad argv.** Otherwise the next self-reschedule kills it again. See the hard rule above.

## Related Hermes source references

- Schedule parsing: `/usr/local/lib/hermes-agent/cron/jobs.py::parse_schedule()` — the dispatcher that decides `interval` vs `cron` vs `once` from a string.
- Update path: `update_job(job_id, {"schedule": "every 47m"})` recomputes `next_run_at` synchronously in the same call (line ~872). No two-tick lag.
- Display string: `schedule_display` field always reflects the parsed kind. Watch for `'once in ...'` vs `'every ...'` when debugging.

## When to suspect this footgun

- Cron's `last_run_at` is recent but `next_run_at` is `None`.
- `enabled=False` on a job nobody paused.
- A self-scheduling adapter just shipped, and "silence after one tick" follows.
- Operator says "I saw a notification, then nothing."
