# Route-blocked hold and recovery

Use when the owner elects to **wait for a blocked worker route to recover** rather than switch
mechanism. The goal is that recovery is one unattended action, and the wait costs the owner
nothing but the top-up.

## Why this is its own procedure

The two reflexive responses are both wrong:

- **Fall back to another mechanism** — violates the route contract when the owner chose to hold.
- **Idle-poll in the session** — burns turns, and the session eventually ends with the staged work
  stranded and the brief unrecoverable.

The work is therefore: finish everything that does not require the route, then hand recovery to a
watcher.

## Diagnose the blocker class first

Route blockers and pinning errors need opposite responses, and the probe output distinguishes them:

| Evidence | Class | Response |
|---|---|---|
| `402`-style balance/quota text, reproduced with the catalog default AND an explicit id | **route** | Escalate; owner decides hold vs. alternate mechanism |
| Error only with one specific model id; catalog default works | **pinning** | Your bug — fix the id and retry, do not escalate |
| Probe passes but the long worker produces nothing | worker/artifact defect | Not a route blocker; see the completion-watcher and worker-lifecycle references |

A marker probe that fails on an explicit id and ALSO fails on the catalog default is provider-level.
That second probe is what rules out your own pinning error, so always run both before escalating.

## Staged recovery artifacts

Write all four before ending the session:

1. **`brief-<route>.md`** — the complete worker brief, with the owner's answered scope and
   deliverable decisions already baked in. No open questions.
2. **`HANDOFF.json`** — route, model, exact provider error text, the reproductions that ruled out
   a model-id fault, owner decisions, pinned input hashes, artefact paths, `EFFECTS=NOT_PERFORMED`,
   and the literal next action.
3. **`run-<route>-<task>.sh`** — the probe-gated launcher.
4. **The watcher script** — registered as a scheduled job (below).

## Launcher: probe-gate, then refuse

The launcher must fail closed on its own probe. Shape:

```bash
# 1. Marker probe -> JSON envelope
# 2. Parse: pass ONLY if sentinel is byte-exact AND stopReason == end_turn
# 3. On fail: classify (402 vs other), print ROUTE_BLOCKED=<class>, exit 3
#    -> and say in the output that NO fallback occurred, so the refusal is legible later
# 4. On pass: dispatch the long worker, redirect stdout/stderr to separate files
# 5. Reconcile the ARTIFACTS on disk, not the exit code
#    -> report ARTIFACT_PRESENT/MISSING with bytes and sha256 for each expected output
# 6. Report COMPLETE/INCOMPLETE from artifact presence
```

Two details that matter:

- **Exit code 3 is the blocked signal.** A distinct code lets the watcher and any future reader
  tell "route blocked" apart from "worker ran and failed."
- **Reconcile artifacts, never the exit code.** A probe can pass while the long worker produces
  nothing; the launcher must say `ARTIFACT_MISSING` rather than inferring success.

## Watcher state machine

State lives in a one-word file (`.watch-state`) so silence is the default and speech is a transition.

| Prior | Now | Output |
|---|---|---|
| (none) | blocked | Armed notice, emitted **once** |
| blocked | blocked | **Silent** — no output, no Discord message |
| blocked | ready | Dispatch launcher in background + report expected artifact paths |
| * | complete | Report terminal STATUS from the findings file |
| ready | ready | Silent (dedupe holds) |

Evaluating `complete` FIRST — by testing for the findings artifact before probing — avoids a wasted
probe once the run has landed.

## Registering the watcher

`hermes cron` takes a **positional** schedule (not `--schedule`/`--command`), and `--script` must be
a script under `~/.hermes/scripts/`. Stage it there, then:

```bash
hermes cron create "*/10 * * * *" \
  --name "<task>-route-watch" \
  --script <staged-script-name>.sh \
  --no-agent \
  --deliver origin
```

`--no-agent` is what makes empty stdout stay silent — the classic watchdog pattern. An agent-mode
job would narrate every tick.

Confirm with `hermes cron list` and force one run (`hermes cron run <job-id>`) to prove it executes
and stays silent while blocked.

## Test all four states before trusting it

Use a stub executable on `PATH` that emits a passing envelope to simulate recovery without touching
the real provider. Verify:

- first run while blocked -> armed message, state written
- second run while blocked -> **no output at all**
- simulated ready -> dispatches, writes state `ready`
- findings artifact present -> reports terminal STATUS

The stub must also prove the launcher reports `ARTIFACT_MISSING` when the route appears healthy but
no artifact lands — that is the case that prevents a false completion.

## Reporting the blocked state

Report to the owner as: `STATUS=BLOCKED`, the exact provider error text, the two reproductions, what
was pinned before the block, what does NOT need the owner (the armed watcher), and the single
`OWNER_ACTIONS=` item. Include the leads already found during triage, labelled as hypotheses the
worker will confirm or refute — never as conclusions.
