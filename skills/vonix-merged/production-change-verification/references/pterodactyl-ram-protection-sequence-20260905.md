# Pterodactyl RAM-protection sequence

Use this reference when an automatic Minecraft RAM-protection action kicks players and recycles a Pterodactyl server.

## Owner-pinned order

The final action path must be an awaited, closed sequence:

1. `kick @a Ram Overload`
2. Immediately send `save-all flush`
3. Wait exactly 15 seconds (`15_000` ms)
4. Send the graceful `stop` power signal
5. Wait exactly 20 seconds (`20_000` ms)
6. Send the `kill` power signal
7. Read authoritative resources/state until the server is `offline`
8. Send the `start` power signal
9. Verify `running` with fresh telemetry, including a valid memory limit/remaining-memory sample when the monitor requires it

`save-off` is not part of this RAM-protection sequence. The kick must settle through the awaited command transport before `save-all`; `save-all` must settle before the 15-second timer; `stop` must be dispatched before the 20-second grace timer; `kill` must complete before offline confirmation and `start`.

## Policy compatibility

The persisted policy may retain `allow_kill` for migration/API compatibility. Normalize legacy `false`, `0`, or omitted values to the fixed RAM-protection behavior rather than allowing an old row or dashboard client to disable the kill step. Add regression coverage proving:

- `normalizePolicy({allow_kill: false}).allow_kill === true`;
- the generated sequence always contains `kill`;
- command/power failure completes as failed and never sends `start` afterward;
- the exact command order and `15_000`/`20_000` waits are observable with an injected sleep function.

## Acceptance and deployment gates

Treat this as R3/R4 player-impacting control-plane work:

- inspect the active service/controller before editing;
- pin the exact candidate, changed paths, pre-change hash, and base identity;
- run syntax, focused, full-backend, negative-path, and scoped-path gates;
- obtain one independent read-only verifier for the exact final pin;
- before mutation, create a verified mode/owner-preserving rollback copy and stage the candidate on the same filesystem;
- atomically replace only the accepted runtime file in a dirty editable checkout; never mirror the whole candidate tree;
- restart only with explicit owner effect authority;
- verify a fresh PID, `active/running`, successful main status, stable restart count, readiness, live runtime-file hash, and an exact sequence read-back;
- retain rollback until the owner requests cleanup.

Do not trigger a real player kick/save/stop/kill/start cycle merely to prove deployment. Report that live cycle separately as not performed unless it was explicitly authorized and independently read back.

## Controller-boundary pitfall

The Venary RAM monitor (`server/services/pterodactyl-ram-protection.js`) and the native MCP safe-restart helper (`/opt/pterodactyl-mcp/restart_jobs.py`) are separate controllers. The latter may still contain an older scheduled restart sequence and must not be silently changed when the request is specifically RAM protection. Identify the active service/process and call path first; deploy and report the exact controller changed.

## Staging pitfall

Keep temporary JavaScript staging filenames ending in `.js` when using `node --check`; a suffix such as `.stage` can produce `ERR_UNKNOWN_FILE_EXTENSION` even when the file contents are valid. If a syntax-check staging failure occurs, inspect the live file, backup, and staged hash before retrying; do not assume the failed command performed an atomic swap or service restart.
