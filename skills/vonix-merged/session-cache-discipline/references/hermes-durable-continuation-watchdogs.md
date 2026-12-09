# Durable continuation watchdogs for dropped gateway/main streams

Use when a long Hermes task must keep progressing even if the Discord/gateway stream drops or the parent session times out.

## Key distinction

- `delegate_task(...)` is useful for parallel reasoning, but it is **not durable** across parent/gateway shutdowns.
- LLM-driven cron runs are durable as scheduler entries, but each tick has a short hard runtime budget. Do not make a single LLM cron tick do a 30–60 minute build/audit loop.
- For long continuation work, prefer a **no-agent cron watchdog** whose script starts (or supervises) a separate tracked worker process and exits quickly.

## Pattern

1. Create a wave/work directory in the repo, e.g. `.hermes/waves/<timestamp>-<task>/`.
2. Put durable state there:
   - `status.md`
   - `heartbeat.json`
   - `findings.md`
   - `verification.log`
   - `reports/`
   - PID/lock files such as `.autoworker.pid`
3. Write a script under `~/.hermes/scripts/` that:
   - checks for an existing live PID and exits silently if work is active;
   - archives stale PID/lock files only after `kill -0 <pid>` proves the process is dead;
   - starts a bounded worker in the background (`timeout 55m ... &`);
   - writes PID + log path to the wave dir;
   - exits quickly so the cron tick succeeds.
4. Schedule it with `cronjob(no_agent=True, script=..., schedule='every 1m', deliver='local')` to avoid chat spam.
5. The worker prompt must be self-contained: repo path, wave dir, safety limits, exact continuation loop, verification commands, and completion marker rule.

## CLI pitfall: top-level `hermes -z` vs `hermes chat`

If the worker needs `--max-turns` or `--source`, use the `chat` subcommand:

```bash
HERMES_ACCEPT_HOOKS=1 timeout 55m hermes chat -Q -q "$(cat "$PROMPT_FILE")" \
  -s skill-one,skill-two \
  -t terminal,file,delegation,skills,todo \
  --accept-hooks --yolo --max-turns 90 --source autoworker
```

Do **not** put `--max-turns` or `--source` after top-level `hermes -z`; those flags are parsed under `hermes chat`, and top-level parsing can treat their values as invalid subcommands.

## Non-interactive write approval pitfall

When a no-agent cron watchdog launches `hermes chat` workers that are expected to write report/status files, `--accept-hooks` alone may not be enough: non-interactive workers can pause at the file-write review/diff prompt and appear "alive" indefinitely while reports remain placeholder. For bounded, repo-scoped watchdog workers with a self-contained safe prompt and narrow writable paths, include `--yolo` alongside `--accept-hooks`, and make the prompt explicitly forbid source/test/config/git/live-server changes. If an already-started worker is stuck this way, terminate its process group, archive the pid file as stale, patch the launcher, and let the watchdog respawn it.

## Verification checklist

After creating or patching the watchdog:

- `bash -n ~/.hermes/scripts/<watchdog>.sh` or `python3 -m py_compile ~/.hermes/scripts/<watchdog>.py`.
- Run the script once manually and confirm it prints `STARTED ... pid=...` or a clear started-route list.
- Confirm the PID is alive with `kill -0` or `ps -p`.
- Confirm the cron entry is `no_agent=True`, script-backed, and locally delivered unless the user explicitly wants origin notifications.
- Run the cron once and confirm it exits `ok` and does not spawn a duplicate while the PID is alive.
- Tail the worker log and check that it has moved past CLI argument parsing and past any review/diff approval prompt into actual agent work.
- Verify at least one durable artifact changes (`status/*.json`, report size/mtime, or completion marker), not just that a PID exists.

## Anti-patterns

- A cron tick that repeatedly calls a long LLM prompt directly and times out while holding a stale lock.
- Assuming a background delegation is durable after a gateway restart.
- Reporting “watchdog created” without verifying the script actually starts a live worker process.
- Leaving stale lock files without checking whether their PID is alive.
