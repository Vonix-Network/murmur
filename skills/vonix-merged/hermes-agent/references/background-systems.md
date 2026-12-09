# Durable & Background Systems

Four systems run alongside the main conversation loop. Quick reference
here; full developer notes live in `AGENTS.md`, user-facing docs under
`website/docs/user-guide/features/`.

### Delegation (`delegate_task`)

Spawn a subagent with an isolated context + terminal session.

- **Single:** `delegate_task(goal, context)`.
- **Batch:** `delegate_task(tasks=[{goal, ...}, ...])` runs children in
  parallel, capped by `delegation.max_concurrent_children` (default 3).
- **Background:** `delegate_task(background=true)` returns a handle
  immediately and keeps the parent loop going; the child's result
  re-enters the conversation as a new turn when it finishes.
- **Roles:** `leaf` (default; cannot re-delegate) vs `orchestrator`
  (can spawn its own workers, bounded by `delegation.max_spawn_depth`).
- **Not durable.** A backgrounded child is still process-local — if the
  parent process exits, the child is lost. For work that must outlive
  the process, use `cronjob` or
  `terminal(background=True, notify_on_complete=True)`.

Config: `delegation.*` in `config.yaml`.

### Cron (scheduled jobs)

Durable scheduler — `cron/jobs.py` + `cron/scheduler.py`. Drive it via
the `cronjob` tool, the `hermes cron` CLI (`list`, `add`, `edit`,
`pause`, `resume`, `run`, `remove`), or the `/cron` slash command.

- **Schedules:** duration (`"30m"`, `"2h"`), "every" phrase
  (`"every monday 9am"`), 5-field cron (`"0 9 * * *"`), or ISO timestamp.
- **Per-job knobs:** `skills`, `model`/`provider` override, `script`
  (pre-run data collection; `no_agent=True` makes the script the whole
  job), `context_from` (chain job A's output into job B), `workdir`
  (run in a specific dir with its `AGENTS.md` / `CLAUDE.md` loaded),
  multi-platform delivery.
- **Invariants:** 3-minute hard interrupt per run, `.tick.lock` file
  prevents duplicate ticks across processes, cron sessions pass
  `skip_memory=True` by default, and cron deliveries are framed with a
  header/footer instead of being mirrored into the target gateway
  session (keeps role alternation intact).

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/cron

**Long prompts: the `cronjob` tool call can be rejected by the argument parser.** A job prompt of a few KB (a multi-step brief with tables, quoted command strings, or a `<reason>`-style placeholder) may come back as `tool_call 'calls' is not valid JSON: Expecting ',' delimiter` at a stable byte offset — even when a locally-generated `json.dumps` of the identical payload validates cleanly. The failure is in inline argument transport, not in your content, and it is deterministic: retrying the same shape fails at the same offset and burns a round-trip each time. Strip straight single quotes from the prompt first (they are the most common trigger); if it still fails, stop retrying inline and write the job straight to disk:

1. Read `$HERMES_HOME/cron/jobs.json` to get the live schema — copy an existing job's field set rather than inventing one.
2. Back it up, then append the new job in Python with a validated atomic replace: dump to `jobs.json.tmp`, `json.load` it back as a parse check, then `os.replace` over the real file. Never edit tests/live files with a partial write.
3. Set `repeat: {"times": 1, "completed": 0}`, `enabled: true`, `state: "scheduled"`, and `next_run_at` equal to `schedule.run_at`, and `schedule: {"kind": "once", "run_at": "<ISO>", "display": "once at <human>"}`. A one-shot is `kind: "once"`; recurring is `{"kind": "interval", "minutes": N}`.
4. **A disk write is not activation.** Prove the scheduler loaded it with `cronjob action=list` and confirm the job appears with `enabled: true`, `state: "scheduled"`, the expected `next_run_at`, and the intended `deliver` target. `gateway_running: true` in that response confirms the ticker is alive. Only then report the job as scheduled.
5. Guard against duplicates — filter `data["jobs"]` by job name before appending, so a retry never leaves two copies.

Use `deliver: "discord:<channel_id>"` to post a job's result into a specific channel or thread; `failure_deliver` separately routes failure notices so a broken run does not spam a shared channel.

### Curator (skill lifecycle)

Background maintenance for agent-created skills. Tracks usage, marks
idle skills stale, archives stale ones, keeps a pre-run tar.gz backup
so nothing is lost.

- **CLI:** `hermes curator <verb>` — `status`, `usage`, `run`, `pause`,
  `resume`, `pin`, `unpin`, `archive`, `restore`, `list-archived`, `prune`,
  `backup`, `rollback`.
- **Slash:** `/curator <subcommand>` mirrors the CLI.
- **Scope:** only touches skills with `created_by: "agent"` provenance.
  Bundled + hub-installed skills are off-limits. **Never deletes** —
  max destructive action is archive. Pinned skills are exempt from
  every auto-transition and every LLM review pass.
- **Cost:** the deterministic inactivity/prune sweep runs for free. The
  aux-model "consolidate overlapping skills into umbrellas" pass is
  **off by default** — opt in with `curator.consolidate: true` or
  `hermes curator run --consolidate`. Routine background curation costs
  zero tokens.
- **Telemetry:** sidecar at `~/.hermes/skills/.usage.json` holds
  per-skill `use_count`, `view_count`, `patch_count`,
  `last_activity_at`, `state`, `pinned`.

Config: `curator.*` (`enabled`, `interval_hours`, `min_idle_hours`,
`stale_after_days`, `archive_after_days`, `backup.*`).
User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/curator

### Choosing a mechanism for work that must outlive the turn

An interactive agent is not a loop. Its work stops when the turn ends, so promising that
something "keeps running" is a claim about a durable mechanism, not about intent. Pick by
required lifetime:

| Need | Mechanism |
|---|---|
| Returns in this turn or the next few minutes | `terminal(background=True, notify_on_complete=True)` |
| Must survive the turn, bounded, one shot | same, plus `persist_on_release=true` |
| Must run on a schedule for hours/days, agent present or not | `hermes cron` (`cronjob` tool) — the only mechanism that already knows about sessions, delivery targets and failure routing |
| Must run a local driver script on a fixed cadence, independent of Hermes | a `systemd --user` `.timer` + `.service` pair |

On hosts without `crontab` (many minimal or immutable distros), the user-level systemd
timer is the mechanism: write `~/.config/systemd/user/<name>.{service,timer}`, then
`systemctl --user daemon-reload && systemctl --user enable --now <name>.timer`, and confirm
with `systemctl --user list-timers <name>.timer` showing a NEXT time. Prefer `hermes cron`
when the job should report through Hermes (delivery, `context_from` chaining); prefer the
timer when the job is a plain shell driver with no agent turn in it.

Whichever is chosen, the driver must be able to fail: see the no-op-gate rule in
`delegating-parallel-builds` — a scheduled loop whose completion test cannot fail will
report finished work that does not exist.

### Kanban (multi-agent work queue)

Durable SQLite board for multi-profile / multi-worker collaboration.
Users drive it via `hermes kanban <verb>`; dispatcher-spawned workers
see a focused `kanban_*` toolset gated by `HERMES_KANBAN_TASK`, and
orchestrator profiles can opt into the broader `kanban` toolset. Normal
sessions still have zero `kanban_*` schema footprint unless configured.

- **CLI verbs (common):** `init`, `create`, `list` (alias `ls`),
  `show`, `assign`, `link`, `unlink`, `comment`, `complete`, `block`,
  `unblock`, `archive`, `tail`. Less common: `watch`, `stats`, `runs`,
  `log`, `dispatch`, `daemon`, `gc`.
- **Worker/orchestrator toolset:** `kanban_show`, `kanban_complete`,
  `kanban_block`, `kanban_heartbeat`, `kanban_comment`, `kanban_create`,
  `kanban_link`; profiles that explicitly enable the `kanban` toolset
  outside a dispatcher-spawned task also get `kanban_list` and
  `kanban_unblock` for board routing.
- **Dispatcher** runs inside the gateway by default
  (`kanban.dispatch_in_gateway: true`) — reclaims stale claims,
  promotes ready tasks, atomically claims, spawns assigned profiles.
  Auto-blocks a task after `failure_limit` consecutive spawn failures
  (default 2; configurable via `kanban.failure_limit` or per-task
  `max_retries`).
- **Isolation:** board is the hard boundary (workers get
  `HERMES_KANBAN_BOARD` pinned in env); tenant is a soft namespace
  within a board for workspace-path + memory-key isolation.

User docs: https://hermes-agent.nousresearch.com/docs/user-guide/features/kanban
