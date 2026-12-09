---
name: recurring-job-runs
description: Use when a scheduled job silently no-ops or floods.
license: MIT
author: Venix Agent
version: 1.0.0
category: devops
---

<!-- provenance: hermes-oro:devops/recurring-job-runs sha256:8fb3d4333da47b35; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Operating recurring jobs

A recurring job runs unattended, so its failure modes are the ones nothing tells you
about: it runs, exits 0, and changes nothing — for days.

## When to Use

- Authoring or reviewing a scheduled/cron job.
- A job reports the same status forever, or reports having nothing to do while its work is
  clearly unfinished.
- A job is "waiting" on a limit and you need to know whether the limit is real.
- Repeated, near-identical notifications arrive from a job that already finished.

Not for one-off tasks, and not a substitute for evidence-gated acceptance of whatever the
job produces.

## Agent-run or script-only — decide deliberately

**Owner standing preference: recurring operational jobs that touch live systems must be
agent-run** — an agent turn that reads the result, recovers, verifies, and reports — not a
bare script ping. A `no_agent: true` job can only exit; when it fails at 03:00 nobody is
left to notice, recover, or explain. Do not assume a job's `no_agent` value from the
existence of a working script.

- **The right hybrid keeps both.** Leave `script:` set so the scheduler executes the
deterministic pipeline, and set `no_agent: false` so the agent receives that stdout as
context and supervises. Effects that must never be improvised (stopping a server,
replacing a world, rotating archives) stay in the script; judgement (stage verification,
recovery, honest reporting) belongs in the prompt.
- **State which side owns execution, in the prompt, or the effects run twice.** If the
scheduler already ran the script, the prompt must say so and forbid a second run — a
supervisor that re-launches a pipeline whose first stage stops a live server doubles the
outage. Conversely, if the agent is the executor, do not also attach `script:`.
- **Bound the agent's recovery authority.** Name the exact recovery scripts allowed and
  forbid destructive repair (never delete, overwrite, or redeploy a world on its own
  judgement), and require it to establish live state before acting.
- **A job prompt is code that goes stale.** Script-created jobs keep absolute paths from
  the host they were written on; after any host, path, or WSL-to-native migration, re-read
  the stored prompt and repoint it. A prompt naming a deleted interpreter path or a removed
directory fails before the real work starts.
- **Model resolution:** a job follows the main agent model unless pinned. `pinned: false`
  releases a stale lock; leaving an old pinned model/provider pair behind surfaces as a
  funding or auth error at fire time, which reads like a provider outage rather than the
  stale pin it is. Confirm the change by listing the job and checking the fields that
  matter (`no_agent`, `model`/`provider`, `script`, `enabled_toolsets`, `next_run_at`) —
  not by assuming the update call did what it said.

## The one design rule

**A job must be able to re-derive its own state. A cached state file may speed it up; it
may never be the final authority on whether to act.**

Every "skip because we're blocked" branch is a place where the job can wedge itself
permanently, with no error and no output. Two hard guards make a skip safe:

1. **Freshness bound.** The cached state must carry its own timestamp, and the job must
   ignore it once it is older than a small multiple of the job's period.
2. **Plausibility bound.** A value that is absurd on its face (a reset far beyond the
   interval the provider actually uses) is corrupt. Treat it as absent.

If either guard fails, the job **acts** — it does not skip. Skipping is the failure mode;
acting wastefully is merely inefficient.

## Self-driving build loops: the gate is the only authority

A loop that picks work from a ledger, dispatches a worker, and records status is the
highest-risk job shape because it *reports progress*: a loop doing nothing looks identical to
one working. Three defects cause that, all presenting as normal operation — a **no-op gate**
(`true`) that flips unwritten items to DONE, a **double-prefixed brief path** that silently
skips the worker and runs the gate against an unbuilt tree, and **gating with no brief**,
which records a meaningless failure. Guard all three by refusing to proceed when the brief or
gate is absent, and let only the gate command write `DONE` — never a worker report.

**Distinguish a drained ledger from a misconfigured item.** Once every remaining item lacks a
brief, the same refusal fires on every tick, so the journal fills with non-zero exits and a
loop that has simply finished its armed work is indistinguishable from a broken one. Give the
driver a distinct benign terminal state for "nothing dispatchable" (or print the count of
unarmed items and exit 0), so `systemctl --user status` stays a real signal. Check that state
before reporting the loop healthy *or* broken: an `active` timer with a red service is one or
the other, and only the driver's own message says which.

An "autonomous loop" driven from a conversational turn stops when the turn ends. Only a
detached scheduler survives — say which mechanism is in place rather than claiming continuous
work. Wait on a marker the job writes, never a fixed `sleep`.

Full ledger shape, guard code, systemd timer recipe and residue checks:
`references/self-driving-build-loops.md`.

## Authoring rules

1. **Never synthesize a state value.** Persist only what the tool actually reported. A
   timestamp computed by adding a duration to a previous one is a fabrication that will
   silently gate the job. If you did not observe it, do not store it.
2. **A blocked report requires a real attempt.** The prompt must forbid reporting
   "quota exhausted" / "blocked" / "nothing to do" without having attempted an action on
   that run and observed the refusal. An asserted blocker with no attempt is a guess.
   Preserve the raw provider response before summarising it: model-generated prose can
   misstate the selected backend, quota class, or reset time, while the raw exit/status
   and artifact read-back are the evidence.
3. **Dedupe only on unchanged state.** Suppress a repeat only when the job observed
   nothing new. Any change in the underlying count always reports. If the count is below
   target, "nothing to do" is false by construction — inspect instead of suppressing.
4. **Forbid self-modification.** The prompt must state that this is an existing job and
   that the run must never create, update, pause, or remove any cron job, however much the
   task text sounds like a recurrence request.
5. **Bound every wave.** One bounded unit of work per run, a wall-clock timeout, and an
   explicit stop condition. Long work goes to a durable artifact, not into the job's own
   memory.
6. **Kill precisely.** Terminate the known child by explicit PID. Never use a broad
   `pkill`/`pkill -f` pattern in an unattended job — it can kill unrelated processes the
   owner is using.
7. **Read back the artifact, not the exit code.** For any job that produces a file, the
   success test is the file on disk with verified properties (signature, dimensions,
   size, row count). A zero exit, a log line saying OK, or a worker's self-report is not
   the artifact.

## Scheduling a job that can destroy something

A maintenance job that stops a service, replaces data, rotates backups, or migrates state is a
different class from a fetching or reporting job: the cost of a double-run or a late run is real
damage, not wasted effort. Design these deliberately.

- **One execution path, many triggers.** A weekly timer, a boot trigger, an hourly reconcile tick
  and an agent cron may all exist, but every one of them must call the *same* small gate that
  decides whether to act. Independent trigger paths each able to launch the work is how a
  destructive job runs twice.
- **Key the ledger on the occurrence that was SCHEDULED, not on when you ran.** `2026-10-23` stays
  the key whether the work happens at 00:00 Friday or 03:40 Saturday; keying on the actual run date
  lets a catch-up mint a fresh key and undo the duplicate protection.
- **Claim once, never auto-relaunch a claim.** A second trigger that observes an existing claim for
  that key exits quietly. Re-running a claimed occurrence requires an explicit, audited reset.
- **Catch-up must expire.** Reconcile a missed occurrence only within a bounded window (a small
  multiple of the period), then record `MISSED` and alert. A maintenance countdown/server stop that
  fires days late is worse than a skipped cycle.
- **Capacity and precondition guards belong BEFORE the first irreversible step** — never after a
  service has been stopped. Each refusal must be provably side-effect-free, and the guard should
  record *why* it refused so the next tick can retry rather than guess.
- **A restart is not a rollback.** Once deployment or replacement has begun, restarting the service
  does not restore the prior state. Either rehearse a real restore from the retained backup and
  verify identity/content after it boots, or classify the outcome as degraded — never report
  "unchanged" because a process came back up.
- **A post-step ACCEPTANCE gate must tolerate what the tool legitimately leaves behind.** A gate
  that demands zero residue from a tool which never achieves zero aborts the job *after* the
  destructive work is already done — every single run — so the job never reaches its final stages.
  Measured: a chunk-trim tool correctly left 697 of 41,416 qualifying chunks (1.7%) and 83 flagged
  region files (8.2%), and a `== 0` gate failed the run on both. Calibrate the threshold from a real
  run's residue, accept a bounded tolerance, report the percentage, and keep genuine corruption
  (unreadable/unparseable output) as the hard failure. Zero-variance is not rigor; it is an
  unachievable precondition.
- **When a post-step self-check reports zero of something visibly present, suspect the counter, not
  the work.** A count that comes back `0` immediately after a successful step is a measurement
  defect — verify it against ground truth (list the files yourself) before letting it fail or pass
  the run. Prefer an interpreter-based count over a shell utility whose PATH resolution can differ
  between the interactive shell and the job's environment.
- **A large working set must be cleaned by the job itself, every cycle.** When the authoritative
  copy lives upstream (a provider-side backup or archive), the local download/extract/package is
  disposable: delete it after a verified success, keep only logs and the manifest. Skip this and the
  job's own free-space guard eventually refuses every future run — a self-inflicted outage that
  looks like a capacity problem.
- **Make guards overridable, but keep the refusal default.** The owner may accept paging, latency
  or slower execution to get the run; expose thresholds as environment overrides instead of
  hard-coding a refusal they cannot lift. Defaults stay conservative.
- **Scope the verifier to exactly what the worker was told to touch.** When the owner narrows a
  job's scope, narrow the acceptance check in the same change. A verifier that still inspects every
  branch/dimension/table the job is no longer allowed to touch will fail by construction — the
  untouched regions legitimately violate the rule the job applies elsewhere — and the failure reads
  like a broken job rather than a mismatched gate.
- **Classify outcomes, don't collapse them into `failed`.** `SKIPPED_CAPACITY`, `MISSED`,
  `FAILED_SAFE` (nothing destroyed, service healthy), `ROLLED_BACK` and `DEGRADED` say different
  things about data; one generic failure alert hides which is true.
- **Choose the execution host on measured CPU and RAM first, disk second.** Free disk says nothing
  about whether the job can run: a pipeline needing a multi-GB JVM heap cannot execute on a 1 vCPU /
  1.6 GiB box, and running it on one that also serves production is worse than not running it.
  Check `nproc`, available memory and concurrent production load before committing a host — and if
  the owner has already chosen the host, state the risk once and design within their choice.

Full state machine, ledger fields, implementation order and anti-patterns:
`references/destructive-recurring-job-scheduling.md`.

## Diagnosing a job that stopped doing anything

Work outward from the job's own claims; do not start by re-reading its logs for errors,
because a wedged job produces none.

1. **Read the last few run outputs.** If the recent runs are all the same message, or all
   suppressed, that itself is the finding.
2. **Find the state/gate file the job consults.** Read it and compare its mtime to its own
   claimed timestamp. Contradiction between them is the signature of corruption — a value
   rewritten on a later run while claiming an earlier reset means two different sources
   are writing it.
3. **Test the claimed blocker with the cheapest real action.** Do the smallest possible
   unit of the real work (one item, one call, one file) and see whether it succeeds. This
   single probe is what separates a real limit from a self-inflicted one. Do this *before*
   any code archaeology.
4. **Check the provider's actual usage/entitlement page** rather than trusting the job's
   cached numbers. Vendor pages show separate windows (e.g. a rolling short window and a
   separate weekly cap) and a job that records only one of them will miscalculate.
5. **Delete the stale gate and run the job's real command once, watched.** Confirm the
   count moves.
6. **Fix the prompt so the class cannot recur** — add the freshness and plausibility
   bounds and the "a blocker requires an attempt" clause. Fixing the state file alone
   leaves the design defect in place.

## Pitfalls

- **A staleness guard that only checks a timestamp is worthless if the timestamp itself is
  invented.** The freshness bound on the *file* is what catches a fabricated *value* —
  both are needed because they fail independently.
- **A short "max minutes"-style argument does not stop a remote generation.** A browser-
  or API-side job keeps running and keeps consuming budget after your wrapper exits. Kill
  the process; do not merely time out.
- **Re-sending a large reference payload on every turn is the dominant cost** of a
  multi-turn job, not the model's output. Send reference material once and continue the
  same session.
- **Starting a fresh session per pass discards accumulated context** and forces the model
  to re-derive it, which is both slower and worse. Continue the existing conversation;
  make "new session" opt-in.
- **A job that silently falls back to a cheaper/lower model degrades a whole pass without
  an error.** Abort with a non-zero status when the requested model or route is not the
  one actually selected; never continue and label the output as the requested model's.
- **Long queues of identical completion notices are usually stale**, from runs finished
  before a fix landed. Acknowledge briefly; do not re-report the same findings as news.
- **Verify the job will actually run what you think** — read the script's real default and
  its model/route resolution instead of assuming from its name or docs. For image-capable
  agent CLIs, also distinguish the outer agent model from the delegated image backend;
  the `--model` flag and live model catalog do not prove which image model consumed quota.
  Capture the complete response and require a verified artifact before recording progress.

## Reporting a job's health to the owner

The owner treats a status report as actionable, so lead with the alert, not with task
narrative. State the observed count, what changed, and whether the job is actually doing
work — and if you have to correct an earlier figure, give the corrected number plainly.
Never report "waiting" without having tested the gate on that run.

### A monitor digest must not re-forecast from the same data

A continuity digest that recomputes a projection each tick will contradict itself: a step
function read as a 30-minute slope produced "2.1 h to cap" in one message and "154 h to cap"
in the next, from the same series. Rules for a monitoring/telemetry job:

- Report **observed** quantities (current value, peak in window, delta since last run) and
  leave the conclusion stable until the data changes shape.
- Separate plateau rate from burst magnitude for anything staircase-shaped; a single
  GB/hour over a window containing one step is an artifact, not a rate.
- When a previous digest's conclusion no longer holds, say so explicitly as a correction
  rather than silently emitting a new number.

## Monitor-gated jobs (cheap wake, silent status)

A `monitor:` change-detector — a script or URL whose stdout is hashed each tick — costs one
API call and no tokens while nothing changes, and wakes the agent only when it does. That is the
right shape for "investigate when X happens" jobs. Its whole value depends on the output being
**stable in the absence of the event**, so the monitor script itself is the thing to get right.

- **Trigger on a monotonic event, never on arithmetic over a cached value.** Deriving a session
  start as `now - uptime` recomputes a slightly different number every tick, because the panel
  caches the uptime field — the output changes constantly and the agent is woken on every cycle.
  Detect the event by the signal going *backwards* (uptime reset, counter reset) and keep the
  stored line verbatim for the life of the session.
- **Swallow transient states deliberately.** A restart passes through `offline`/`starting` before
  `running`; printing the previous line for those states makes one restart produce one wake
  instead of three.
- **Threshold bands need ascending order and hysteresis.** Compute a band as the number of
  ascending thresholds crossed, and only step down once the value is a full unit below the band it
  was in. A list written descending and indexed ascending mislabels every reading (24.5 GB reported
  as the highest severity) and inverts the up/down comparison so real escalations never fire.
  Unit-test the band function against a `(value, current_band)` table before shipping it.
- **Keep separate events in separate monitors.** Concatenating "restart" and "memory band" into one
  line makes a threshold crossing wake the restart investigator, which then reports a restart that
  never happened. One probe per event class, one job per probe.
- **Owner standing preference: monitoring jobs do not post to chat.** Use `deliver: 'local'` and
  append findings to a status file (one file the owner or a later session can read), rather than
  messaging on every wake. Ask before turning any of it back on; do not "improve" silence into
  alerts.
- **Validate the gate with one manual `run`.** The first tick is the baseline and always executes,
  which exercises the prompt end-to-end and confirms the probe line the agent receives matches what
  the script prints. Then confirm the next scheduled tick is silent.
- **A probe path is relative to the profile's `scripts/` directory, not the home directory.**
  `monitor: "scripts/boot_probe.py"` resolves to `<profile>/scripts/scripts/boot_probe.py` and the create
  call is refused with the doubled path in the error — pass the bare filename
  (`monitor: "boot_probe.py"`). Same rule for `script:`.
- **The probe runs in the scheduler's environment, not the agent's.** It gets no interactive shell,
  no exported variables and no dotfiles from the session that authored it, so it must load its own
  credentials (parse the profile `.env` for the API base URL and key) rather than assuming
  `$PANEL_URL` exists. A probe that dies on a missing variable prints an error line, the hash
  changes, and the agent is woken for nothing.
- **Separate the recorder from the interpreter.** A cron wake is minutes late by design; any evidence
  that exists only during the event is gone by then. Keep an always-on watcher that samples fast
  (10 s) and, at the moment it crosses a threshold, pulls the surrounding context (log tail, debug
  tail, resource snapshot) into a timestamped evidence directory — then let the cron job only
  *interpret* what the recorder already saved. A monitoring design that waits for the agent to wake
  before collecting evidence will keep reporting that the evidence was unavailable.
- **On internal failure, print the previous stable line — not an error.** Wrap the observation call:
  on exception, emit the last good line (or a fixed sentinel) so an API blip or rate-limit produces
  no change and no wake. Reserve a *changed* output for a real event; log the failure to a file if
  you need the visibility.

## Owner asks to stop a job

"stop reminder <job name>" / "stop the <name> job" is a removal request for that job's
deliveries, not an instruction to stop whatever it was monitoring.

1. `cronjob_manage(action='list')` and match the job by its `name` — never act on a job id
   recalled from earlier in the conversation without confirming it still exists.
2. Remove it (not pause) when the wording is "stop"; pause only when the owner says pause
   or expects to resume. Report the removed id and schedule.
3. **Say what is still running.** Detached watchers, recorders, and systemd units are
   separate from the cron job and keep running — name the ones still alive and offer to
   stop them, so "stopped" is not read as "nothing is watching the server any more".

## Durable restart and slot-idempotency verification

For the exact disposable-home, SIGKILL, JSONL, registry-only-gap, negative-control, and
manual-recovery procedure, load `references/durable-scheduler-verification.md`. The durable
JSONL records—not memory, process health, a registration response, or a wrapper verdict—are
the acceptance source for slot identity and idempotency.

- Treat a run-log record and a job definition as separate durable state. A log can prove that
  a job ran, but it cannot restore a job that never fired; persist and verify the registration
  snapshot independently.
- Exercise both asymmetric restart states: a registry present with no run-log marker must
  start, restore the unfired job, and fire its due slot; an existing run log with a missing,
  corrupt, or unsupported registry must refuse startup rather than silently starting empty.
- Add a disabled-restore negative control and a restart test that does not call the registration
  endpoint a second time. Otherwise a test can pass by accidentally re-registering the job.
- Before calling the probe passed, read the JSONL and quote the literal result marker, the
  exact slot-N record count before and after SIGKILL, the distinct next-slot record/count, and
  the one registration response. Report the literal marker verbatim (`=== RESULT: PASS ===`),
  not a paraphrase or a truncated wrapper status; a pass claim without those counts is
  provisional.
- Explain expected provider failures separately from scheduler failures. A no-token probe may
  record a failed provider outcome while still proving exactly-once slot persistence; do not
  erase that distinction or call the provider failure a scheduler pass.
- For corrupt-state recovery, have doctor name the exact registry path and require manual
  restoration of a valid versioned snapshot or explicit re-registration before restart; never
  auto-delete the log or manufacture an empty registry.
## Verification checklist

- [ ] The job can render its state from observation, and its cached gate carries a
      freshness bound and a plausibility bound
- [ ] No synthesized timestamps or derived state values
- [ ] "Blocked" / "nothing to do" is permitted only after a real attempt in the same run
- [ ] Suppression is conditional on observed-unchanged state; any count change reports
- [ ] Prompt forbids creating/updating/removing cron jobs from inside the run
- [ ] Each run does one bounded wave with a wall-clock timeout and an explicit stop rule
- [ ] Child processes are terminated by explicit PID, never a broad pattern
- [ ] Success is asserted from the artifact read back off disk, not from an exit code
- [ ] A monitor's output is byte-stable across ticks when no real event occurred (no now-derived
      or clock-derived values in it), and its band/threshold logic is unit-tested
- [ ] A wedged job was probed with a real single-item action before any code changes
- [ ] The provider's own usage/entitlement page was checked, not just cached values
