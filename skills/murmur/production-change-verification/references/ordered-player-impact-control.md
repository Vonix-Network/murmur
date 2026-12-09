# Ordered player-impact control effects

Use this reference when a Venary/Pterodactyl scheduler sends a player-facing console command and a separate power/lifecycle request for the same Minecraft server.

## Core invariant

A console-command HTTP response is transport evidence only. It proves that the panel accepted the command request, not that Minecraft has executed it or that players are already disconnected. Therefore the sequence must be explicit and awaited:

```text
announce final warning
→ save/flush and save-off where required
→ send player kick command
→ await command-request completion
→ bounded settle interval
→ re-check operation is still executing
→ dispatch power.stop
→ verify authoritative offline
→ for restart only: dispatch start
→ verify fresh boot/readiness
```

Do not use fire-and-forget promises, `Promise.all`, or concurrent power dispatch for these ordered effects. Keep the interval a named constant and bind it to the candidate contract. In the validated Venary R27 repair, the settle interval was exactly `2,000 ms`.

## Cancellation and terminal-state safety

The irreversible claim must precede the save/kick path. Cancellation should close once the operation enters the irreversible phases. After the settle timer completes, re-check the durable operation state before dispatching stop; a cancelled, failed, completed, or otherwise terminal operation must not be resurrected by a delayed callback.

The wait is not a substitute for authoritative player/offline evidence. It only prevents the separate stop request from racing the kick request. A live player-impacting test still requires fresh target identity, current player evidence, explicit owner effect authority, and post-action read-back.

## Regression pattern

Use an injected fake clock and record the dispatch timestamp of every fake client request. Assert both:

1. the kick request appears before the `power.stop` request; and
2. `stop.at - kick.at === SETTLE_INTERVAL_MS`.

Also retain coverage for restart versus shutdown path closure, cancellation during the wait, terminal-state recovery, and rejection of arbitrary user-supplied commands or kill actions.

## Route and activation read-back

Resolve the actual application mount before probing. In the Venary service, the Pterodactyl router is mounted at `/api/pterodactyl`, so Scheduled Actions read routes are:

- `/api/pterodactyl/scheduled-actions/status`
- `/api/pterodactyl/scheduled-actions/history`

Without credentials, these protected routes should return the application’s expected authentication response (currently HTTP `401`), not a guessed-route `404`.

For a source candidate activated through a systemd service, separately record:

- exact accepted source-file hashes;
- owner effect authority and rollback handle;
- pre/post PID and service start time;
- `active/running`, exit status, restart count;
- a candidate-specific startup marker;
- readiness/health response;
- protected route read-back;
- database/schema read-back when relevant.

A running process or startup marker proves activation/readiness only; it does not prove the live Minecraft command/power behavior.

## Dirty editable runtime trees

If the service runs directly from a dirty checkout, enumerate tracked and untracked state before restarting. A restart reloads the broader runtime tree, not just the reviewed files. Require explicit owner authority for that whole-tree reload or stage an isolated immutable release. Preserve unrelated paths and record their count exactly from the final status read-back; if metadata counts disagree, create a metadata-only reconciliation record instead of rewriting historical authority evidence.

## Evidence boundary

Record source acceptance, service activation, and live player-impact execution as separate states:

- `ACCEPTED_PRE_EFFECT` — source candidate passed parent gates and independent review.
- `ACTIVATED_VERIFIED_WITH_RESIDUALS` — the accepted source was loaded by the service and readiness/protection read-backs passed.
- Live scheduled restart/shutdown — a separate player-impacting effect requiring its own target, player, console/power, offline/boot, and operation-history evidence.

Never promote a command acknowledgement, process-active state, or protected-route `401` into proof that a player was kicked before power-off.
