# Pterodactyl RAM-protection restart resilience

Use this reference for production Minecraft/Pterodactyl controllers that automatically restart a server after a resource threshold breach.

## Root failure pattern

A graceful Pterodactyl `stop` may remain in `stopping`. If the controller waits too long and has no bounded recovery branch, the history can contain a shutdown attempt with no subsequent `start`. A failed `wait_offline` row is evidence of an incomplete action, not proof that the server restarted or that the user path is healthy.

## State machine

Keep this order:

1. Announce the exact bounded maintenance reason.
2. Send `save-all flush`.
3. Send `save-off`.
4. Kick players with the exact bounded reason.
5. Send graceful `stop`.
6. Poll the authoritative resources/state endpoint for `offline` for at most **45 seconds**.
7. If the target policy explicitly enables kill escalation, perform a fresh state probe:
   - `offline` → do not kill; proceed to start.
   - explicit non-empty non-offline string → send exactly one `kill`.
   - error, timeout, empty, non-string, or unknown → fail closed; send neither `kill` nor `start`.
8. After kill, confirm authoritative `offline` again.
9. Send `start`.
10. Verify `running` plus the required fresh telemetry/readiness contract.

When the first offline wait succeeds, skip both kill and the post-kill wait. When kill escalation is disabled, an offline timeout remains a failed action. Never place kill before the first offline wait.

## Player and identity gates

Before any live power effect, pin the panel lane, server name, server ID, target environment, current state, and player impact. Server IDs are panel-scoped and may collide across panels. A state/resources diagnostic that does not include player count does not prove zero players; do not convert a missing field to `0`. If the owner supplies a current player count, label it explicitly as owner-reported.

Do not induce a stuck-stop or kill path as a live test while players are online. Exercise the behavior with deterministic tests or a disposable target. If a real event occurs, preserve the restart history and verify post-action state separately.

## Policy scope

`allow_kill` is an explicit per-server policy. Enable it only for the exact affected panel/server identity after owner authority and candidate acceptance. Do not broaden a one-server repair to every enabled policy. Read back the exact row after mutation and verify unrelated rows remain unchanged.

## Candidate and runtime evidence

For a controller code change:

- preserve unrelated dirty-tree work and scope the candidate to controller/tests;
- run focused tests, full backend tests, syntax/diff checks, and relevant build/lint gates;
- freeze exact file hashes and a candidate digest;
- obtain one independent read-only review against that exact candidate;
- treat reviewer rejection as a successor trigger and re-review the successor;
- activate only after acceptance, then verify the service PID/active state and monitor startup marker;
- keep code acceptance separate from service restart, policy mutation, and Minecraft power authority.

Runtime evidence should include the exact service activation time, policy read-back, current game-server state, player-impact evidence, and the preserved history row. `running`, service-active, or a console acknowledgement alone is not readiness proof.

## Negative cases

At minimum test:

- server becomes offline before the 45-second boundary → no kill, then start;
- server remains explicitly `stopping`/non-offline after 45 seconds with `allow_kill=true` → one kill, offline confirmation, then start;
- `allow_kill=false` with offline timeout → fail at `wait_offline`, no kill/start;
- fresh state probe errors or returns unknown/empty → fail closed, no kill/start;
- post-kill offline wait fails → failed action, no blind start;
- start/boot telemetry is missing or invalid → no successful terminal status.

Preserve failure history instead of deleting or rewriting it to make the dashboard appear clean.
