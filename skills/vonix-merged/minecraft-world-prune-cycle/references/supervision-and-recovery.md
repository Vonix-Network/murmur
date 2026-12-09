# Supervision and recovery boundaries

A world-prune job has two different safety problems:

- **Workflow failure:** a stage returns an error while the parent process is alive.
- **Supervisor failure:** the parent is killed, the host disappears, or the process dies
  between an external effect and its durable marker.

Do not solve both with an LLM. The live effect path must remain deterministic; a model
may summarize status but must not decide whether to start, stop, delete, restore, or
publish a recovery claim.

## Required sequence

1. Record the initial server state before the first disruptive stage.
2. Persist a phase marker before each irreversible step.
3. Write the point-of-no-return marker immediately after `/world` deletion, not after
   deployment verification.
4. On a handled failure before the point of no return, restart the original world only
   when this run can prove it changed `running` to `offline`.
5. On a handled failure after the point of no return, restore the archive recorded by
   this run, wait for extraction to settle, verify real files and dimensions, then boot-
   verify from a fresh log identity and `Done (...)!` line.
6. Keep unknown evidence non-destructive: an unreadable state read must not become a
   zero count, a clean boot, or permission to delete.

## Independent watchdog requirement

Add an independent deterministic supervisor when hard termination, host loss, or a
stop-request race is in scope. It must not be a child whose fate is coupled to the
pipeline. It needs:

- durable run identity, phase, initial state, and point-of-no-return state;
- single-instance ownership separate from the pipeline lock;
- bounded read-only polling with cumulative failure tracking;
- an explicit action matrix: restart unchanged world before deletion, recover recorded
  archive after deletion, and **NO-ACTION + alert** when evidence is ambiguous;
- read-back verification after every power or file effect;
- a lease, deadline, and stale-run policy so an old watchdog cannot act on a new run;
- an audit record that names the exact evidence used for each action.

An `EXIT` trap is useful for normal exits but is not proof against `SIGKILL`, power loss,
or a termination window between an API effect and its marker. Treat those conditions as
separate fault classes and test them explicitly.

## Fault-injection acceptance matrix

Before calling the unattended workflow hardened, rehearse each case in a disposable or
staged environment and read back the exact target state:

| Fault point | Required outcome |
| --- | --- |
| Before countdown | No player-facing effect; no server mutation. |
| During countdown before stop | Server remains running; stale phase is reconciled. |
| Immediately after stop request | Supervisor distinguishes requested stop from inherited offline state and restores the original world if the run dies. |
| During archive creation | Server does not restart until archive activity is quiescent; original world remains intact. |
| After `/world` deletion | Recorded archive is the only recovery source; do not start on a missing or partial world. |
| During decompression | Wait for stable listings; refuse boot on unreadable or incomplete evidence. |
| After start before fresh `Done` | Treat readiness as unknown or failed according to semantic exit code; never accept a stale log line. |
| During post-boot monitoring | Roll back only on a fresh, high-confidence complaint; unreadable logs remain unknown. |
| Parent `SIGKILL` or host loss | Independent supervisor resumes from durable state or leaves the server untouched and raises an actionable alert. |

A passing code review is not evidence for these cases. Acceptance requires a fresh,
read-only verifier plus read-back evidence from each fault-injection rehearsal.

## Manual takeover and asynchronous archive creation

When an owner aborts a live run or takes over after a stage failure, use this order:

1. Read the server state, phase marker, lock, process list, deletion marker, and run ledger.
2. Confirm the automated controller has exited before issuing manual stage commands.
3. Preserve the failed phase and reports; do not delete markers as a shortcut to resume.
4. Pin one exact archive name from the rollback pool. Prefer the newest archive only when
   its role is clear; if near-duplicate archives exist, record why the selected one wins.
5. For `/files/compress`, treat a client timeout or transport error as **UNKNOWN**. The
   panel may continue the asynchronous compression after the request returns an error.
   Re-list the root until the expected new archive appears, then require two successful
   size readings to agree before using it.
6. Cross-check the pinned size through both the panel listing and SFTP `ls -l`; after
   download, require local `stat` to equal the same value before `tar -tzf` or extraction.
7. Validate the archive structure and extracted `world/` before any trim or deployment.

Do not compare a compressed archive's byte count directly with the uncompressed world
folder. The useful identity is panel size = SFTP size = local downloaded size, followed
by full tar and world-tree validation.

An owner abort must also suppress automatic recovery actions. A pipeline that records
`running -> offline` and later restarts the server cannot distinguish its own clean stop
from an operator cancellation unless a durable owner-abort/cancel marker is part of the
run state. Require that marker before a watchdog or parent trap may start the unchanged
world.
