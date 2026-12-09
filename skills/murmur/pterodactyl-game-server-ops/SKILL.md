---
name: pterodactyl-game-server-ops
description: Operate Minecraft servers through Pterodactyl; use for health, crashes, console, restarts, files, deploys, and fleet work.
license: MIT
author: Oro / Vonix
version: 2.4.0
category: devops
---

<!-- provenance: hermes-oro:devops/pterodactyl-game-server-ops sha256:9313a1f21baa3954; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; redaction: references/mysql-database-provisioning-acl.md captured Pterodactyl panel DB password in source reference (verbatim carry) -> password=<REDACTED-FLAGGED> per brief §6 secrets rule (flagged to Pargon) -->
# Pterodactyl Game-Server Operations Router

Use for Pterodactyl-backed Minecraft server health checks, logs/crash triage, console commands, player-safe restarts, file/modpack changes, fleet surveys, moderation, rollback mitigation, or deployment verification.

## Default posture and gates

- Read-only first. Verify the current signed/runtime MCP inventory before choosing a tool or script.
- When the owner names or abbreviates a Pterodactyl server, treat that as a live-panel task even if a similarly named local repository or test tree exists. Resolve the shorthand against a fresh listing on every approved panel and match the immutable `identifier`; display names, acronyms, and cached maps are aliases only. Resolve the server through every approved live route (Pterodactyl panel, Vonix/Venary control-plane API, then configured MCP) before inspecting local files; local pack files are not production evidence.
- For a requested local development copy, use the read-only hot-mirror procedure in `references/local-dev-copy.md`: resolve the identifier on every panel, check disk headroom, parse the profile `.env` in Python, treat `DONE` as incomplete when the mirror log contains `SKIP`, retry signed downloads with a fresh URL and `--http1.1`, independently compare the fresh remote path manifest, and classify live runtime drift instead of demanding byte equality from logs/world/player data. Preserve the source properties, bind the dev copy to loopback on a distinct port, protect the destination, and report that it is not a backup.
- Distinguish capability discovery from credential state: an absent MCP toolset does not prove the site/API lacks the operation, and an unset key in the current shell does not prove the owner has no approved key elsewhere. Report the exact missing route or credential boundary without printing or guessing secrets.
- Confirm panel lane, server name, server ID, Minecraft/loader/Java identity, target environment, and player impact. IDs are not globally unique across panels.
- Before any mutation: explicit action authority, fresh state/player count, target Minecraft/loader/Java identity, and either a verified backup or a named reversible file-level rollback whose scope is explicit; always require a read-back path. When the owner requests a world archive, make its verified completion a prerequisite even for a config-only change; a config backup is not a world backup.
- Fleet mutations default to dry-run first. Require an explicit live-apply step after dry-run review.
- Skip Cobblemon Journeys server id `fd02e4d8` on every fleet/action path unless the owner authorizes that server in the current turn. Report the skip; do not silently omit it.
- For a join failure, inspect the client exception together with the exact server mod artifact, install side, and publisher's matching client/server release pair before recommending any client-pack change. If the owner expects existing clients to work unchanged, prioritize a server-side correction candidate; a client send rejected before transmission can leave no matching server exception. Compare same-version side-specific JARs rather than assuming an equal version string means compatible packaging. Report the proposed swap as unverified until a real client joins; no production swap follows from diagnosis alone.
- Never infer health from `running`; require fresh logs/readiness and stable post-boot evidence. The inverse is equally true: **never report a server `stopped` from an `unknown` read.** A snapshot returning `state_resources_unknown` / `error.code=UNAVAILABLE` means the resource endpoint did not answer — the daemon may be detached, the record orphaned, or the panel rate-limiting. Cross-check with `list_servers` (limits and identity still resolve for a live record) and a second snapshot before characterizing state, and report `state unverified` rather than `stopped` when both agree on unknown.
- **Treat contradictory control-plane and user-path evidence as a control-state conflict.** If Pterodactyl reports `stopping`/`offline` while the uptime or log clock advances, the console authenticates, or a fresh Minecraft status handshake answers, do not send another countdown, stop/start/power command, or call the server offline. Capture two resource reads, the newest log timestamp, console/auth result, and protocol status; then wait for the existing action to resolve or obtain explicit operator adjudication. A panel `stopping` flag can coexist with a live process, so a power acknowledgement is not permission to stack a second effect.
- **When the owner requests live maintenance updates, use a read-only monitor with the requested interval and expose its process handle in chat.** Emit state, uptime/memory, newest-log clock/size, readiness, and fatal/crash markers; never let the monitor issue power or file effects. Verify the monitor's current process state before trusting delayed gateway notifications, and stop it after stable post-boot evidence.
- A `409 ServerStateConflictException` whose detail says the server **is currently suspended** is an administrative state, not a fault, and `/servers/<id>` still returns `status: suspended` + `is_suspended: true`. Report `suspended`, stop probing that server's files (every file route 409s), and never characterize it as crashed or down.
- **A config directory is not an installed plugin.** `/config/<plugin>/` with a live data store (e.g. `config/luckperms/luckperms-h2.mv.db` with a recent mtime) survives the jar being removed, so its presence proves nothing about the current boot. For any "is X installed / why is X not working" question, confirm from boot evidence in `/logs/latest.log` or `debug.log` before drawing a conclusion, and check whether other mods have already fallen back because of the absence — a permission or economy plugin vanishing silently degrades every mod that gates on it. See `references/luckperms-fleet-configuration.md` for the exact log lines, the H2 group-set read, and the `${VAR}` credential-indirection trap that makes a hand-rolled panel probe return a misleading 401.
- **A mod-presence audit reads loaded files, not filenames.** `/mods` listing proves a file exists; `debug.log`'s `Loading mod file /home/container/mods/<name>` lines prove it loaded. For a fleet question about what is installed vs running, prefer the load lines, and report the exact per-server mod count you actually parsed rather than an estimate.
- An ID present in `PTERODACTYL_ALLOWED_SERVER_IDS` that resolves to a null identity (`name`/`uuid`/`owner` all null, `upstream_bytes=0`) is a **stale allowlist entry**, not a server in an odd state. Report it as a scope-config defect with the exact ID and leave the allowlist edit to the owner; do not retry it as a health probe.
- For player-present or data-loss-sensitive restarts, the default sequence is `scripts/safe_restart.py`: configurable warning minutes, a T-30-second warning, `save-all flush`, `save-off`, player kick, graceful stop, stuck-stop kill recovery, start, and post-boot state verification. `scripts/announce_restart.py` is announcement/power-only and must not replace the save/kick sequence unless the owner explicitly accepts that tradeoff. Include the maintenance reason in each player warning and honor the owner's exact warning cadence; verify delivery separately from command acknowledgement.
- **An NBT edit the owner round-trips themselves is not a server operation.** When the owner attaches a `playerdata`/`.dat` file and asks for a change, return the edited bytes and touch no panel file route. A mid-run "no need to change on server, just update the NBT and send back" is a scope correction, not a preference — drop the live plan on that message. Mechanics, round-trip proof, and the required diff report: the `minecraft-player-progress-reset` skill's `references/playerdata-nbt-surgery.md`.
- **An attached SQLite state database is an offline artifact, not live server state.** Read schema and integrity before using it; never overwrite the supplied source/target files or infer current player state from a snapshot. For old→new merges, use `sqlite-snapshot-merge`: copy the new DB to a candidate, insert old-only primary-key rows with new-wins conflicts, make the result self-contained, and independently verify the exact row-set union.
- Never deploy `latest`, unknown-provenance JARs, unreviewed dependency substitutions, or a pack that has not passed exact version/supply-chain/compatibility checks.
- Treat an owner-supplied companion or side-fix JAR as an independent production candidate: ZIP-test and SHA-256 it, read its loader/side/dependency metadata, inspect mixin targets or bytecode without executing it, match mandatory dependency versions against both the pinned pack and fresh live `/mods`, upload to a path whose persistence is read back, install only while authoritative offline after the main swap, and require the fix's own post-boot load evidence before acceptance.
- Treat a public CurseForge/Modrinth client archive as a source candidate, not a server pack. Inspect its manifest and payload before staging; if it contains dependency references and overrides but no verified server-runtime payload, resolve the publisher's server pack or build a separately identified derived candidate with side classification, live-vs-pack delta, and owner approval. ZIP validity, HTTP success, filename, complete HEAD resolution, and matching game/loader metadata prove transport or identity only—not server suitability.
- For a CurseForge server-pack update, require the file metadata to identify the exact project/file and `isServerPack=true`, verify the archive hash and ZIP integrity, then diff its manifest file IDs and overrides against fresh live `/mods`, `/config`, and `/kubejs` inventory. Treat a server pack containing only `manifest.json` plus `overrides/` as a delta source: resolve only changed/new manifest files, preserve live-only operator JARs/configs, and never wholesale-extract a client or stock config tree over production.
- Keep preparation announcements separate from the actual maintenance window. A message that promises a future warning is not countdown authorization; start the countdown only after the exact deployable candidate, rollback scope, and fresh player read pass their gates.
- During preflight, avoid broad raw reads of secret-bearing configuration files. Prefer a sanitized allowlist or bounded redacting parser before persistence; if a raw read exposes a credential, do not repeat or use it, and report rotation as a separate owner action unless authority explicitly includes rotation.
- Never print credentials or signed URLs. Use secrets only inside bounded delivery scripts; report names/set-state only.
- Workers and scripts produce candidates; Hermes owns acceptance. External effects remain separately owner-authorized.
- When the owner elects to coordinate a maintenance window manually in chat, remove every Oro-side one-shot/recurring schedule for that effect before starting—remove it rather than merely pausing it, then verify the job is absent with `hermes cron list`/status; use one current-session supervisor with absolute wall-clock marks so a delayed or duplicated scheduler cannot stop or restart the fleet unexpectedly.
- For a player-present wall-clock window, launch the supervisor before T-15, wait to the absolute T-15 timestamp, record the actual first-warning timestamp, and preserve the 15-minute minimum; a late start is an evidence event to report, not a reason to compress the cadence.

### Startup-incident and readiness triage

For a reported start failure, separate **panel state**, **Minecraft boot progress**, **user-path readiness**, and **historical crashes** before forming a cause. Read the server identity and resources snapshot, then fetch a fresh `latest.log`, enumerate crash reports, and capture the current clock. Correlate every crash timestamp with the current boot window; a recent crash report can explain an earlier restart without being the cause of the boot being inspected.

For a post-update crash audit, pin the update's boot timestamp for each server, inspect every crash report created after that timestamp, and search the current log for subsequent `Starting minecraft server`, `Done`, `FATAL`, crash-report, and restart markers. Read the first exception and the first mod-owned frames, not only the final `running` state; a server that recovered is still a server that crashed. Report each server separately, distinguish a crash from a non-fatal error or boot failure, and preserve the exact artifact versions present when the crash occurred versus the versions live after recovery.

Use this order:

1. Pin the panel/server identity, loader, Minecraft version, Java runtime, invocation, memory limit, and allocation. Match by the server identifier, not display name.
2. Read `resources` twice with a short interval and fetch the latest log tail. Record `current_state`, resource values, the log's newest timestamp, and whether the log is still advancing. Do not call a server stopped, hung, or healthy from one panel snapshot.
3. Find the boot markers in order: JVM/ModLauncher start, dedicated-server start, bind/listen, `Done`, any `Dedicated server took` or equivalent final-load marker, first authoritative `list` response, and any `Server is still starting`/stop/crash lines. Report the measured intervals instead of treating the first `Done` marker as final readiness.
4. If a public allocation exists, perform a TCP connect and a real Minecraft status handshake using the live protocol version. A panel `running` state, an open TCP port, or a successful status response alone is not full join acceptance, but together they distinguish panel/startup failure from a reachable server; require a real client join when the incident is join-specific.
5. If `Server is still starting` continues after `Done`, classify it as deferred mod/lifecycle initialization until disproven. Attribute only what the log proves (for example, world/data reload, database initialization, recipe/loot analysis, or thread-pool startup); do not name one mod as the root cause when several components overlap.
6. Inspect current crash reports and watchdog reports separately. Repeated identical exceptions across multiple reports are a recurring runtime defect and should be reported even when the current boot succeeds; historical watchdogs or mod-loading failures must not be relabeled as the current start cause.
7. Report four distinct outcomes: current panel state, current user-path readiness, startup delay/mechanism, and recurring unresolved defects. Keep remediation as a candidate; diagnosis does not authorize a live mod/config change or restart.

Pitfalls:

- **Never treat `running`, `Done`, or a process exit as readiness** — modded servers can continue deferred initialization and reject joins after those markers.
- **Never blame the panel before reading the current log clock and doing a protocol probe** — the panel can be healthy while the game lifecycle is still loading, or the game can be healthy while a stale log misleads you.
- **Never attribute a current boot to the newest crash file by filename alone** — crash directories persist across restarts, so timestamp correlation is the causal gate.
- **Never call an empty `list` result zero players without freshness evidence** — a stale log echo or a console-only response can look identical to a genuine empty roster.
- **Do not collapse a long startup into one guessed culprit** — large modpacks commonly have overlapping deferred database, data-reload, recipe, loot, worldgen, and executor work; preserve the measured evidence and label untested attribution as a hypothesis.

### Native-thread OOM and async chunk-I/O triage

For `OutOfMemoryError: unable to create native thread`, classify the failure as a thread/resource-allocation failure before discussing heap size. Collect all crash reports in the affected window, the panel server record, resources snapshot, effective invocation, current mod/config listings, and a fresh log; parse each report's `JVM Flags`, memory used/committed/max, virtual-memory and swap lines, allocation site, thread names/IDs, and save/watchdog stack. A low heap-used value with `Thread.start0` or `ThreadPoolExecutor.addWorker` is not a Java heap OOM.

Treat panel variables, `CUSTOM_FLAGS`, `user_jvm_args.txt`, `variables.txt`, `run.sh`, and nested `@argfile` contents as candidate inputs only. The crash report's `JVM Flags` line and the live invocation are authoritative; trace every `@file` include and prove which route the supervisor actually executes. Never report a requested heap cap as active until the JVM flags or an equivalent fresh runtime probe shows it.

For modded async chunk-I/O failures, inspect the exact loaded JAR read-only, including nested JARs, and use bytecode or class metadata to prove whether constructors start threads, whether a config key gates the mixin, and whether a parallelism setting limits workers or only task concurrency. A config such as `replaceImpl=false` is not evidence of an effective disable when the crash stack still names the corresponding rewrite mixin. `globalExecutorParallelism` and cache limits are not substitutes for a per-storage thread cap. If the panel exposes `threads: null`, request host/cgroup `pids.max`, `pids.current`, memory limits/current, and `ulimit -u`; do not infer an unlimited host task budget from a null panel field.

Keep C2ME or equivalent async chunk-I/O disabled on live until a staged candidate proves effective JVM flags, responsive `list`, exploration-load freeze improvement, clean `save-all flush`, and watchdog-free graceful shutdown. A running panel state is not this proof.

### Player-kick packet and entity-NBT branch

For a post-join `Internal Exception` or `EncoderException`, load `references/player-kick-packet-triage.md` before proposing a restart, entity removal, or mod change. Correlate the player disconnect, packet class, item/entity payload, and server-thread entity stack; do not label the incident a network failure from the disconnect text alone. Inspect existing mixins and exact exception handling before proposing a new fix. Report the observed failure, causal hypothesis, and tested remediation separately; a stack trace confirms a failing path, not that a proposed fix works. Preserve complete data and useful diagnostics rather than muting exceptions or truncating packets. Clearly distinguish a configuration workaround or text diff from a compiled mixin JAR, and label untested remediation as a hypothesis.

### Announcement authority is a separate grant from maintenance intent

A player-facing countdown is an **irreversible public broadcast** and needs its own explicit go-ahead. Owner discussion of a *mechanism* — "it should have shutdown mode", "do 15 then regular warning counts", "how would we apply this" — establishes capability and cadence preferences only; it does not authorize starting the clock. Distinguishing the two is the whole point: capability questions are answered, execution waits for an unambiguous start instruction ("go", "begin", "start it").

Once started, every announcement is already delivered and cannot be recalled; a cancellation notice is the only remedy and it advertises operator error to the whole playerbase. Treat a countdown as warranting the same pre-flight discipline as the stop itself. If the archive/swap route is still unproven, the correct move is to report the blocker — not to run the countdown and discover the gap at T-0.

If you broadcast in error, recover in this order and do not bury it: stop the countdown process and verify it is gone, send **one** clear retraction naming that it was sent in error, then report exactly which messages reached players and when, plus any other side effect the probe created (probe files, test writes). A countdown that ran is a disclosed incident, not a silent cleanup.

### Swap-aware player and restart gate

When an archive, config edit, or file swap must occur between stop and start, do not use a single restart signal that hides the stopped boundary. Before announcing, verify the selected supervisor supports a stop-only phase and that the archive and write/read-back routes satisfy the approved contract; a restart dry-run does not prove those later phases. Read player count immediately before maintenance; if players are online, use the owner-approved warning window, then `save-all flush`, verify save completion from fresh log/console evidence, `save-off`, kick players, independently confirm zero players, stop, wait for authoritative `offline`, complete the required archive and file change with read-back, and start. A console-command acknowledgement is transport evidence only; it does not prove saves completed, players left, or the server is offline.

## Route by task

| Task | Load |
|---|---|
| One player lost / stuck / wrong dimension / needs moving to given coords | `minecraft-player-location-recovery` (console read commands, symptom→cause table, localised NBT rules, read-only probe script) |
| Attached SQLite homes/state DB lookup or old→new snapshot merge | `sqlite-snapshot-merge` (read-only integrity/schema gates, new-wins union, self-contained candidate, independent read-back) |
| One player reset, wipe, quest/claim/inventory change | `minecraft-player-progress-reset` |
| Ordinary panel identity, read-only server info, utilization, or evidence | `server-manager-operations-baseline` + `server-manager-evidence-pack` |
| Complete local development copy of one server | `references/local-dev-copy.md` (read-only hot mirror, manifest verification, local safety configuration) |
| Crash/log or client join/disconnect triage | `references/crash-triage.md` |
| Announced/player-present restart | `references/announced-restart.md` |
| Persistent panel schedule warning edits | `references/announced-restart-workflow.md` (persistent schedule section) |
| World/archive staging or trim | `references/world-archive.md` |
| Full cross-panel migration/swap | `references/cross-panel-migration.md` |
| Fleet operation (≥2 servers) | `references/fleet-operations.md` |
| Mod/JAR deployment | `references/mod-deployment.md` |
| Modpack install/update | `references/modpack-deployment.md` |
| Moderation/permissions | `references/moderation-and-permissions.md`; for LuckPerms group design, the "config dir ≠ installed plugin" boot-log check, H2 group-set read, and `${VAR}` credential indirection see `references/luckperms-fleet-configuration.md` |
| Watchdog or rollback mitigation | `references/watchdog-and-rollback.md` |
| Local Pterodactyl panel install/admin | `references/local-panel-install.md` |
| Switch VonixGuardian SQLite → panel MySQL | `references/vg-panel-mysql-switch.md` |

Load at most two deep references normally. If a requested branch has no usable effector or signed/trusted capability, fail closed with `BLOCKED:effector`.

### Owner-authorized staged update with a panel world archive

For a staged mod update where the owner explicitly requests a warning and archive sequence, keep the phases strict:

1. While the server is running, upload/extract the immutable candidate under `/staging`; verify the manifest and SHA-256 of each staged binary through signed downloads, not only file counts or sizes.
2. Start the owner-requested warning only after the staging gate passes. If the owner specifies a 15-minute warning, honor it exactly; never shorten it because the server appears empty or quiet. If the owner explicitly waives the warning, invoke the safe-stop helper with an empty warning set and `--no-start`, then verify the server is offline before the archive/swap phase; do not use a generic restart that hides the stopped boundary.
3. Use the swap-aware safe-stop path: flush saves, verify fresh save evidence, kick players, independently confirm zero players, stop, and wait for authoritative `offline`.
4. If the owner requests a panel archive after shutdown, use the file-manager compression route only after `offline`: `POST /files/compress` with the stopped `world` path. A `200` is request/transport evidence, not completion. Re-list the root until the new archive appears, record monotonic size growth, and require size plus `modified_at` to remain stable across multiple polls before continuing. If it never appears or stabilizes, fail closed and do not swap.
5. Rename old JARs to reversible `.pre-<version>-<timestamp>` names, move staged JARs into `/mods`, hash/read back the final files, then start. Require fresh boot/readiness and preservation gates before any public announcement. Add a Minecraft protocol status handshake to the readiness packet when a public allocation is available; panel `running` alone is not connection readiness.
6. Keep the original world and archive; report archive path, final byte size, observed growth/stability, and rollback scope separately. A panel archive is not proof that a production backup slot exists. Clean only the staging tree after the boot/readiness gate; the Pterodactyl file-delete route is `POST /files/delete`, not `DELETE`, and the final listing must prove the staging path is gone.

### Same-world pack update when a current world archive cannot be produced

Separate **world-mutating** updates from **pack-only, same-world** updates before choosing the rollback gate:

1. For a world replacement, trim, or move, a fresh verified world archive/backup remains mandatory. If `POST /files/compress` returns success but no new archive appears and stabilizes, stop; do not mutate the world or start a partial deployment.
2. For an explicitly owner-authorized same-world pack update, leave `/world` in place and swap only named pack directories (`mods`, `config`, `defaultconfigs`, `kubejs`, `libraries`). If the fresh world archive fails, the fallback is valid only when the owner has approved the pack-only scope and the rollback scope is recorded as such; do not represent an old root tarball as a fresh backup.
3. Before the swap, record the world-preservation marker (`/world/level.dat` existence and size, plus the world path). Rename old pack directories to `.pre-<version>-<timestamp>` with `PUT /files/rename`, decompress the exact candidate, and read back the expected directories/mod count before starting. Never delete or rename `/world`.
4. After boot, verify the current boot window reaches `Done (...)`, no current crash/FATAL/datapack-failure marker exists, the expected mod set is present, and `/world` remains present. A changed `level.dat` size after boot is normal runtime mutation; it is not proof that the world was replaced. Report the before/after marker and the stronger path-preservation evidence separately.
5. If a wrapper process exit conflicts with its structured output, treat the wrapper as a failed/ambiguous gate until the output is reconciled by an independent live read-back. Never accept from the wrapper's claimed status or from `running` alone.

### `POST /files/write` can persist the request body wrapper — write configs over SFTP and byte-compare

A `204` from the panel write route is transport acknowledgement, and at least one panel fork stores the **whole JSON request body**, leaving the file as `{"content": "{\n  \"database\": …"}` — a JSON object whose only key is `content`, holding the real config as an escaped string. The file stays valid JSON, so `json.loads` succeeds and the top-level key set is merely wrong (`['content']` where the schema expects `['actions','database','queue',…]`) rather than raising.

The read that hides it: `GET /files/contents` returns the same envelope the daemon stored, so a write-then-read-back with **both legs on that route is self-consistent and proves nothing**. The defect only surfaces when the consumer is the game server, which parses the file as its own config and finds no settings at all.

- Write config files over **SFTP `put`** and read back with SFTP `get`, then compare bytes against the exact local file you wrote. Byte equality is the only read-back that catches a transport mangling structure.
- Take the pre-change backup before the first write, and fetch it back over SFTP — an API-route backup captures the wrapped form if the file was already corrupted.
- If a config has already gone through the route, `GET /files/contents` it and compare its top-level key set to the expected schema. If it is a single `content` key, unwrap it, apply the change to the unwrapped object, and rewrite over SFTP from the backup.
- Binding a password into a URL compounds this: a generated credential containing `@`, `:`, `/`, or `+` breaks any `user:pass@host` form, and a length-only verification passes a password that was truncated at the first `@`. Compare the value, not its length.
- **The raw-body `?file=` form is the working binary-safe variant** on TGH when both JSON and multipart fail. `POST /files/write?file=%2Fmods%2Fx.jar` with `-H 'Content-Type: application/octet-stream' --data-binary @x.jar` returns `204` and writes the true bytes — verified by downloading the file back and comparing SHA-256 (`70aad629…` matched both sides, 5,202 bytes). The trap is the JSON body form, not the route. Send JSON `{"file":…,"content":…}` to this route on a jar and you get HTTP `422 The file must be a string.` or an inline-wrapped file; send multipart and you get `422`. Always close with download + SHA-256, never with the `204`.

### SFTP details are on the server object, not a `/sftp` route

`GET /api/client/servers/<id>` carries `attributes.sftp_details` = `{ip, port, username}` (TGH: `us21.thegamehosting.com:2022`, `jkggeawt`). The obvious `/api/client/servers/<id>/sftp` returns **404 `The route … could not be found`** — do not read that 404 as "SFTP is unavailable", it only means that sub-route does not exist. Password auth is required; an SSH key alone returns `Permission denied (password,publickey)`, and the panel does not expose the SFTP password over the client API, so ask the owner rather than guessing or resetting it.

### Rename is the swap primitive — the API has it, no MCP tool does

No Pterodactyl MCP build in this fleet exposes a `rename` tool, but the client API route exists and is the fastest swap mechanism: `PUT /api/client/servers/<sid>/files/rename` with `{"root":"/","files":[{"from":A,"to":B}]}`. Verified on Linggango: root→root, root→subdir, and subdir→root all return `204` and move whole directory trees regardless of file count. That makes the swap step a metadata operation instead of a re-upload.

**Keep the rename root at `/` for cross-directory moves.** Use relative paths such as `from: "staging/mods/foo.jar", to: "mods/foo.jar"`; setting `root` to `/staging/mods` and `to` to `/mods/foo.jar` resolves the destination beneath the source root and can create `/staging/mods/mods/foo.jar`. Read back both source and destination after every cross-directory batch before starting the server.

**A `204` is not proof of a working route.** A rename against nonexistent paths also returns `204` (the daemon no-ops). Always prove the mechanic with a real created fixture, read the result back, then delete the fixture — never infer route availability from an empty-payload status code.

Companion route: `POST /files/compress` returns `200` and creates `<archive>-<UTC>.tar.gz` in the target root even when the named file list does not exist (it produced a 35-byte stray archive during a probe). Always re-list the directory and delete any probe artifact; a stray archive on prod is a real side effect.

### Staged-update downtime budget

Downtime = stop + swap + boot. Every byte crosses the wire while the server is still running. Proven mechanics on TGH:

- Signed upload: `GET /files/upload` → `attributes.url` (a `wing-<node>.thegamehosting.com:8080` host, NOT the panel host) → multipart POST → `200`.
- Server-side extract: `POST /files/decompress {"root":"/staging","file":"x.tar.gz"}` → `204`. Lets one tarball replace thousands of per-file uploads.
- Swap: directory `rename` (above). Never `rm -rf` a live dir; rename it to `<dir>.pre-<ver>-<TS>` and keep it as the rollback.

### Prefer the write-capable profile for mutations

Oro's `pterodactyl` block is deliberately read-only (15 tools, no upload/power/console). `venix` carries the full 25-tool set (upload, power, console, backups) plus its own `pterodactyl2` for kinetic. For an authorized mutation, dispatch to the `venix` profile or use the client API directly; do not widen Oro's tool set just to perform one operation.

### Sending a command without the websocket

When you only need to **send** a command and can read its effect from the log, skip the websocket entirely:

```bash
POST /api/client/servers/<sid>/command   {"command":"save-all flush"}   -> 204
```

A `204` is transport acknowledgement only. Read the effect back from `/files/download?file=%2Flogs%2Flatest.log` —
`saved the game` / `All chunks are saved` for a flush, or the `Players Online: N/M` line after a `list`. Reach for the
websocket only when you need the reply frame itself (a `list` answer on a server that does not echo command output to
the log, or output you must distinguish from other players' activity).

**Whether `list` reaches `latest.log` is per-server, not universal.** Some servers write
`Players Online: N/M` plus a name list into the log; others keep the reply only in console frames. Try the log read
first — it is one authenticated download and far cheaper than a socket — and fall back to pumping console frames if the
line does not appear. Do not conclude the command failed, or that the route is broken, from an empty log search alone.

### Console commands from a read-only profile

With no console tool exposed, reach the server console over the panel websocket.

**Render console output as hostile terminal text, not HTML.** Panel output commonly carries ANSI SGR escapes, and mod/plugin output may contain arbitrary user-controlled text. In a browser control board, parse supported SGR color/style codes into DOM spans or text nodes, strip non-SGR CSI control sequences, and never assign console data through `innerHTML`. Keep the line buffer bounded, reset style state when clearing/reconnecting, and preserve missing/unavailable readings as explicit unavailable states rather than substituting zero. Browser-verify plain text, 16-color, 256-color, truecolor, reset/bold/dim/underline, line splitting, buffer bounds, and an HTML-like injection probe; require no raw escape sequences and no injected elements before accepting the renderer.

The `Origin` header is mandatory — without it the handshake is refused with `HTTP 403` and a bad key is the wrong thing to diagnose.

1. `GET /api/client/servers/<sid>/websocket` with the bearer key → `{socket, token}`. The `socket` is on the **wings** host (`wing-<node>.<panel>:8080`), not the panel host.
2. Connect with `Origin: <panel base URL>` as an actual websocket handshake header. A socket URL and token alone are insufficient: Wings can reject a handshake without the panel origin before the auth protocol begins. In Rust `tokio-tungstenite`, convert the URL with `IntoClientRequest`, insert `Origin` with the trimmed panel base URL, then call `connect_async(request)`.
3. Send `{"event":"auth","args":[token]}` and wait for `auth success`. A `jwt error` frame can arrive first as normal handshake traffic; do not surface it as an auth failure or close the socket solely because it appeared.
4. Send `{"event":"send command","args":["<command>"]}` and read `console output` frames. Wings commonly sends `stats` as `args: [JSON.stringify(stats)]`, not `args: [{...}]`; decode the first string before reading `cpu_absolute`, `memory_bytes`, `disk_bytes`, `network_rx_bytes`, `network_tx_bytes`, and `uptime`.
5. If a web control board wraps the panel client, keep the REST/MCP envelope separate from the browser DTO: the panel resource response typically nests readings under `attributes.resources`, while the board's state endpoint must flatten them to the exact fields its renderer consumes. Test both the nested REST envelope and string-encoded websocket stats; otherwise a successful request can honestly render every metric as `—`.

`list` is the authoritative player count read-back — parse its `There are N of a max of M players online: ...` line. A command echo or a `200`/acknowledgement is transport evidence only; it does not prove the command took effect, that players saw an announcement, or that a save completed. For a chat broadcast, confirm the `[Server] <message>` line actually appears in console output.

Two mechanics that decide whether you are looking at a real answer or at silence:

- **`list` output may be console-frame output or log output, depending on the server.** Where it lands in
  `latest.log` you can parse it from a plain authenticated download; where it exists only as `console output` frames,
  reading `latest.log` returns nothing and looks like a broken command. Try the log read first and fall back to the
  socket, and treat an `INFO` echo of your command with no result line as *not answered* rather than as answering
  zero players — reconnect and resend once rather than concluding the server ignored it.
- **Never send until `auth success` is observed.** Queue commands only after the auth frame; a send issued into the pre-auth window is silently dropped. Pump frames in a loop with a genuine multi-second window for auth, then send, then keep pumping — a fixed short window that expires before the reply arrives reads as failure.
- Signed wings download of a large `latest.log` can fail with `curl: (92) HTTP/2 stream 1 was not closed cleanly: PROTOCOL_ERROR` while the panel still returns `200` and a valid URL. Retry with `--http1.1`; the URL is good and the transfer protocol is what broke.

#### Separating a bad command from a bad argument

A command that returns `Incorrect argument for command` has **not** told you your syntax is wrong. Brigadier parses the whole command before resolving any selector, so an argument that resolves to nothing (unknown player name, empty server) surfaces as the same generic parse error. Recording that message as "this form is unsupported" writes a false constraint into a skill and makes every future session work around a limit that does not exist.

**Probe syntax with a never-matching selector, not a real target.** This parses the command fully and executes nothing:

```text
execute as @e[tag=hermes_syntaxprobe_never_exists_zz] run <command under test>
```

- Parses clean (no error, no output) → the form is supported; a failure elsewhere was the argument.
- `Incorrect argument for command` → the form genuinely does not exist in this version.
- An `@e[limit=0]` selector is **not** a valid probe: `limit` must be ≥ 1 and fails on its own.

Worked example: `teleport <unknown-name> 0 64 100` and `teleport @s 100 64 100 <dimension>` both return `Incorrect argument for command`, but only the second is a real syntax limit. The 4-argument "coordinates plus dimension" form does not exist; cross-dimension moves are `execute in <dimension> as <target> run teleport @s <x> <y> <z>`. Confirm each conclusion with the tag probe before writing it down.

#### Websocket client pitfalls

- `sslopt={'cert_reqs': 'CERT_NONE'}` raises `TypeError: 'str' object cannot be interpreted as an integer`. Pass the constant: `sslopt={'cert_reqs': ssl.CERT_NONE}` with `import ssl`.
- The `Origin` header must be the **panel base URL**, and the socket host is the wings host — a mismatch presents as a handshake refusal, not an auth error.
- Strip ANSI escapes (`re.sub(r'\x1b\[[0-9;]*m', '', line)`) before matching reply text. Busy modded servers interleave coloured warnings between your command echo and its answer, so an unstripped pattern match silently finds nothing.
- **A chatty console is not a broken console.** Mods that spam warnings (queue overflows, tick diagnostics) push tens of lines between your echo and the reply; keep the pump loop running long enough for the answer to arrive and match on the reply prefix, never on proximity to your echo.

### Player roster — "who is on our servers?"

**The panel's client REST API carries no player data.** `GET /api/client/servers/<sid>/resources` returns `current_state` plus `cpu_absolute`, `memory_bytes`, `disk_bytes`, `network_rx_bytes`, `network_tx_bytes`, `uptime` — and nothing about players. A board built on those readings has no player tile to fill, and no amount of wiring produces one. Do not plan a player count on a panel API call; pick a source from the hierarchy below.

Source hierarchy for player data, best first. Every step is best-effort: a failure falls through rather than blocking the caller.

1. **RCON** (`list`) when the server has credentials configured. Full roster, one TCP round trip, no console traffic, no command written into the server.
2. **Panel console** — send `list`, read the reply off the websocket (or the log, where it lands). Complete names, but it injects a command into the server on every poll; at a 15-second cadence that is ~40k commands/day across a fleet.
3. **SLP status ping** — authoritative for *how many* are online, but its name sample is optional and servers are free to omit, truncate or anonymise it.

RCON protocol notes: length-prefixed little-endian packets, id + type + body + two NULs; auth reply carries id `-1` on a rejected password; read the length prefix then the exact body (one `recv` can return a partial packet or several). Parse the reply defensively — `There are N of a max of M players online: a, b, c` (vanilla/Paper/Fabric) and `There are N/M players online:` (Forge-style) both occur, and a server with a hidden list still answers with counts and no names after the colon.

**Never render a player count without admitting the names you cannot show.** A ping routinely reports `online: 3` with a two-name sample. Measuring the shortfall as `names.len() - shown.len()` yields zero and renders `3/20` above two names with no indication a third exists — a card that contradicts itself. Measure against the server's own online count: `hidden = max(online - shown.len(), names.len() - shown.len())`. The count belongs in the field/cell *label* so it stays exact when the list is trimmed, and any trim or unknown must surface as `+N more` rather than silent omission.

`list` is the authoritative roster — not panel `running`, not a join/leave count, not an ack. With no MCP effector exposed, run `scripts/fleet_players.py --env <profile>/.env`: it enumerates `/api/client` on each configured panel, sends `list` to every running server, and parses the reply out of `logs/latest.log`. Read-only; the only command it sends is `list`.

- **The bundled fleet tools are root-deployment-bound.** `pterolib.discover_panels()` reads only `~/.hermes/config.yaml` (and imports `pyyaml`); `fleet_status.load_env()` reads `/root/.hermes/.env`. Run from another profile they exit `ERROR: no Pterodactyl panels configured` while that profile's `.env` holds perfectly good panel keys. That exit diagnoses a config path, not an empty account: do not relay it to the owner, and do not rewire the tool for a one-off read.
- **Parse the profile `.env`; never `source` it.** A profile `.env` is not guaranteed to be shell. A bare token line makes `source` try to execute it (`line N: <digits>: command not found`), and an unquoted spaced value silently splits. Read `KEY=VALUE` in Python, load names only into the bounded script, and print only key names and counts — never values.
- **A `list` row is stale until its clock is checked.** `latest.log` persists across days; an old `There are 0 of a max of 20 ...` parses perfectly end-to-end and answers the wrong question. Keep the LAST match in the tail, quote its raw line (timestamp included) beside the count, and read it against the probe clock: a count whose line sits minutes old is a stale echo — report unverified, not zero. A server that answers `list` only on console frames gives no echo at all; that is unverified too, and the websocket path is the fallback.
- **Two reply layouts parse differently.** `There are N of a max of M players online: a, b` (vanilla / Paper / Fabric) carries names; `Players Online: N/M` (Forge logger) is count-only. An empty name list with a non-null count means "count only" — say that, never "nobody in particular".
- **A suffix `Range` read of a large `latest.log` can fail with `IncompleteRead`** even though the panel issued a good signed URL. Retry as a full GET and keep the last N characters; do not report the roster as broken from the Range failure alone.
- **Answer shape:** one bullet per server — display name, identifier, panel, state (`running` / `offline` / `suspended`), `count/max` with the log clock, then the names. State every server you did not probe and why: the guard's skip must be visible, or a partial roster reads as the whole fleet. If a server's state flips between two reads a minute apart, give both readings with their times; a `running` with 0 players that now says `offline` is evidence about the box, not conflicting noise to reconcile away.

Secrets live in the profile `.env`; read names into a bounded script, never into output.

**Launch a detached supervisor with the venv's own `bin/python`, never the toolchain base interpreter.** A `systemd-run`/`nohup` unit started on the base binary has no venv `sys.prefix`, so the venv's site-packages are invisible and the unit dies on the first third-party import before writing its own log. Diagnose with `journalctl --user -u <unit>` when the progress file and log are both empty — an empty log is not "it has not started yet", it is a process that never got far enough to open the file.

### Staged-tree delta check is mandatory before a mods swap

A staging directory is a snapshot in time; live operator additions made afterwards are silently dropped by a wholesale replace. On Linggango (2026-10-27) the staged 383-jar tree was missing 4 live jars added after staging was built: `vonixguardian`, `viscord`, `neruina`, `linggangoperf`. Always diff `staged` vs live `/mods` and report the prod-only set as an explicit deletion list before any swap. Also diff non-jar top-level dirs (`kubejs/assets/` was live-only and would have been destroyed by a blind kubejs replace).

**The elimination for that whole bug class: build the staged tree FROM live.** Compress `/mods`, decompress the copy under `/staging/build`, then apply only the intended jar replacements and delete the superseded originals. The staged tree then differs from live by exactly the named set — no operator jar can go missing, and the pre-swap delta check becomes a confirmation instead of a discovery. Used on the 2026-11-16 Linggango VG 2.3.2 update: 388 live jars → 388 staged, delta exactly 2 replacements.

### Renaming a whole folder is the zero-copy swap; uploads to subdirs may silently no-op

A mods swap is two metadata renames, not a byte transfer: `mods` → `mods.pre-<ver>-<ts>`, then `staging/build/mods` → `mods`. Both directions (subdir→root as well as root→subdir) return `204` and move the whole tree; prove each with a real created fixture before the maintenance window. Downtime is then stop + two renames + boot — on Linggango that was ~2.5 minutes for an 890 MB pack.

**Uploads into a subdirectory can return `200` with an empty body and persist nothing, while the identical upload to `/` verifies immediately.** Do not diagnose this as a broken upload lane and do not retry the subdir path indefinitely. Upload to root, then rename into place, and verify both the destination size and that the source left `/`. Two `204`s do not prove a swap: re-list `/mods` and assert the expected add/remove set plus an unchanged jar count.

### Panel backup slots can be zero

`feature_limits.backups = 0` means `create_server_backup` has nowhere to land. Check it during preflight. For a mod-only swap, retain the old JARs under reversible names and record `rollback_scope=mod_jars_only`; that file-level rollback is the primary recovery path. Treat an existing root tarball as an additional, potentially stale fallback: verify its exact size and available integrity evidence, record its age/scope, and never call it a fresh backup merely because it exists.

### "Why is this server using N GB?" — backups are outside `disk_bytes` and outside any walk

Before hunting directories, read `GET /resources` → `attributes.resources.disk_bytes` and sum `GET /backups`. Pterodactyl stores backups **outside** the server's file root, so a walk of `/` can never account for them: one live server showed 20.6 GiB of `disk_bytes` against **112 GiB of backups**, and a "58 GB missing" report was a single backup. Directory sizes are unavailable from the list API — every directory reports `size: 0` — so per-folder totals are your own recursive walk, which both panels rate-limit (`429` above ~12 concurrent listings) and which must finish inside the **tightest** hop's timeout (the CDN edge, not nginx) or return nothing at all. A whole-root walk of a large server will not fit one request; scope it per top-level directory, which is what reconciles. Reconcile against `disk_bytes` and publish the shortfall as a number. Full procedure, retry classification, measured limits, the edge-timeout rule, and the read-only proof: `references/disk-usage-and-file-tree-walks.md`.

### Comparing live vs pack trees: normalize, fetch fresh, then classify

Naive byte-compare of a pack against a live server produces false deltas in both directions. The comparison must use the current panel tree, not a stale local mirror, and must separate bytes, effective settings, and generated state.

1. **Inventory the current live tree.** Recursively walk `/config` with `GET /files/list?directory=...`; record live-only and pack-only paths before comparing content. A prior capture can be stale because startup and runtime mods create or remove files.
2. **Fetch text efficiently and safely.** Use `GET /files/contents?file=...` for ordinary text configs; fall back to the signed `GET /files/download?file=...` URL for binary files or content-route failures. Hash/compare in memory or in a bounded secret-safe workspace; never print credentials or signed URLs.
3. **Normalize line endings before declaring a content delta.** Replace CRLF and lone CR with LF, and treat trailing-newline differences as formatting. A whole-file `diff` caused by CRLF is not an operator setting change.
4. **Compare effective structure where the format is parseable.** Parse properties key/value maps, TOML tables/scalars, and JSON/JSON5 where the parser is reliable; compare JSON arrays as ordered data unless the format's contract defines them as sets. Do not treat generated comments, timestamps, map ordering, or explanatory defaults as effective configuration.
5. **Classify generated/runtime files separately.** Spark activity history, cache metadata, profiler state, temporary files, and other runtime outputs belong in a generated-state section, not in the pack's deployable config delta.
6. **Handle FTB Quests `LGQ1:` conservatively.** `config/ftbquests/**/*.snbt` is `LGQ1:` plus base64 of an opaque stream. Matching decoded lengths with differing decoded hashes proves only equal size, not equal quest semantics. If the payload cannot be decoded and structurally compared, report it as content-different/semantically-unverified and do not ship it without pack-author confirmation.
7. **Report four separate results:** file counts, live-only/pack-only paths, normalized byte differences, and effective-setting differences. A config tree can be byte-different while semantically equal, or semantically different while having no pack-only path.

A useful sanity check: `kubejs` comparing byte-identical to the pack proves the pack is a snapshot of a server already partly updated — it does not mean the whole pack is deployed.

For the reusable panel/API comparison recipe and report shape, load `references/modpack-deployment.md`.

### A "full pack update" is often a small delta

Before planning any swap, diff `mods/` by filename and metadata. A server-pack snapshot can contain a few version bumps while omitting live operator additions. Report the delta as: shared entries, replacements, pack-only additions, and live-only entries that must be retained. Do not describe `N live vs M pack` as "zero net add/remove" when the pack omits operator jars; the safe candidate is the explicit replacement set plus an explicit preservation list. When the delta is small, upload only that candidate while the server runs and reserve downtime for stop, metadata renames, and boot.

### Exact staged JAR verification and preservation classes

A directory listing or file manifest proves inventory and byte count, not binary identity. After upload and extraction, download each staged JAR through a signed file-download URL inside a bounded secret-safe script, compute SHA-256 locally, and compare it to the immutable manifest; repeat at the final `/mods` path after the swap. Do not accept a size-only read-back for a production artifact.

Classify preservation claims before verification. Static configs and operator-managed JARs can be hash-checked. `world/`, `usercache.json`, `usernamecache.json`, logs, and other runtime state are mutable by design; never require them to remain byte-identical after a save/restart. Instead verify that the world and state paths were not replaced, the save/flush gate completed, and the expected preservation markers/config hashes remain present.

Inspect each candidate JAR's loader metadata, dependency ranges, `side`, and `displayTest`. A server-side boot does not prove client compatibility: for mods with a client component or version-matching handshake, require a matching client-pack gate before announcing the update. A client-only mod with `IGNORE_ALL_VERSION` is not evidence that every other changed mod is similarly safe.

### Pack `config/` is defaults, not production

A distributor's server pack ships stock configs. Replacing live `config/` silently reverts operator tuning and **deletes files the pack does not contain**. Real examples from Linggango: `vonixguardian/config.json`, `viscord/viscord.toml`, `viscord/viscord-preferences.json`, `neruina.json`, and `linggangoperf-common.toml` were live-only; `servercore/config.yml` had dynamic performance checks enabled live vs disabled in the pack. The apparent `fastchunkgen.toml` worker-thread difference was only an explanatory default comment; both effective configs used `globalExecutorParallelism = "default"`. Always enumerate the live-only config set as an explicit deletion list and the effective-setting diffs as an explicit revert list before any config ship.

### README inside a pack is not authoritative

`serverpack-slim-6.6.6hf`'s README said "Forge 47.4.10, Java 17"; the pack's own `libraries/net/minecraftforge/forge/1.20.1-47.4.20/unix_args.txt` and `run.sh` pinned **47.4.20**, matching live. Trust the pinned `unix_args.txt`/`run.sh` path and each jar's `META-INF/mods.toml` `loaderVersion` range (`[47,)` here), never the README.

### Google Drive server-pack fetch (current working recipe)

Large shares return an HTML "Virus scan warning" page, not the file. Working sequence verified 2026-10-27 on an 877 MB pack:

```bash
FILEID=<id from /file/d/<ID>/view>
curl -sSLc ./gcookie "https://drive.google.com/uc?export=download&id=$FILEID" -o probe.html
UUID=$(python3 -c "import re;h=open('probe.html',encoding='utf-8',errors='replace').read();m=re.search(r'name=\"uuid\"\s+value=\"([^\"]+)\"',h);print(m.group(1) if m else '')")
curl -sSL -b ./gcookie -D hdrs.txt \
  "https://drive.usercontent.google.com/download?id=${FILEID}&export=download&confirm=t&uuid=${UUID}" \
  -o payload.bin -w "http=%{http_code} bytes=%{size_download}\n"
grep -i 'content-disposition\|content-length' hdrs.txt   # real filename + size
file payload.bin                                          # must be Zip/archive, not HTML
unzip -t payload.bin >/dev/null && echo ZIP_OK
```

Always verify `content-disposition` for the true filename and `unzip -t` for integrity before extracting; a quota-exceeded share returns HTML with HTTP 200.

## Panel identity

The historical Vonix layout has separate servercheap and kineticpanel lanes, but this is routing context, not live capability proof. The current session's signed tool manifest, role/trust scope, and live MCP registration win. Do not hard-code a panel prefix or assume a tool exists.

Verified lane map (re-verify before use; IDs are per-panel):

- `mcp_pterodactyl_*` → `panel.thegamehosting.com`; servers `a0b7f085` Isle of Berk (renders "Isle of Berk (Claws of Berk)"), `9d78d4e1` Linggango, `42854529` Claws of Berk, `bb543502` Jurrasic World, `fd02e4d8` Cobblemon - Journeys, `01a15f29` Deleting Server.
- `mcp_pterodactyl2_*` → `kineticpanel.net`; server `58bc95ef` (renders as Tensura; historically Better MC 6 • Vonix.Network — the display name is mutable, the identifier is not).
- **Display names drift; match on `identifier` only.** A full listing is also how you learn that a mapped ID is gone: a recent account listing returned four TGH servers and did not include `bb543502` or `01a15f29`, so treat this map as a cache to reconcile per session, never as the registry.
- `bbd71a5e` is in Oro's TGH allowlist but resolves to null identity — stale entry, not a server. Report it, do not probe it as health.

**An ID the owner names that is absent from this map is still resolvable — query the panel, do not ask them which server.** Owner-supplied short IDs are authoritative; the map is a cache that goes stale as servers are added. List `/api/client` on every panel you hold a key for and match the `identifier` field:

```python
for name, uk, kv in [('TGH','PTERODACTYL_PANEL_URL','PTERODACTYL_CLIENT_API_KEY'),
                     ('KIN','PTERODACTYL_KINETIC_PANEL_URL','PTERODACTYL_KINETIC_CLIENT_API_KEY')]:
    for o in api(env[uk], env[kv], '/api/client')['data']:
        print(name, o['attributes']['identifier'], o['attributes']['name'])
```

Two reasons this matters beyond convenience: an ID can belong to a panel you were not thinking of, and the resulting name may be useless for identification — a server literally named `TheGameHosting.com - Game Server` is indistinguishable from every other default, so report the resolved name together with its node when confirming which box you are about to stop. Add newly discovered IDs to this map after using them.

### kineticpanel.net Cloudflare gate

`kineticpanel.net` sits behind Cloudflare error 1010 (browser-integrity fingerprint). A bare `urllib` request with no `User-Agent` gets `403` with `error-1010` regardless of a valid key; the MCP's own `vonix-pterodactyl-mcp/1.0` UA returns `200`. Any hand-rolled probe of that panel must set an explicit `User-Agent`, or it will look like an auth failure when the credential is fine. The same 403 does not occur on `panel.thegamehosting.com`.

### Classifying a panel `401`: revoked credential vs bad request

A bare `401 AuthenticationException` does not tell you whether the key is malformed, misrouted, or revoked. Disambiguate with a four-probe matrix before reporting anything, and **use one known-good panel as the control**:

| Probe | Interpretation |
|---|---|
| real key -> `401` | inconclusive alone — could be the key or the request |
| deliberately fake key (`ptlc_AAAA…`) -> `401` | expected |
| **no key at all** -> `401` with a byte-identical body | the panel does not distinguish a real key from a fake one from nothing — the credential is not being accepted at all |
| a *different* panel's key, same probe code -> `200` | proves the probe implementation is sound, so the fault is panel-side |
| `curl -sI <panel>/api/client` -> `302` to `/auth/login` | the panel is up; this is not an outage |

A real key, a fake key, and no key producing the *same* response is the signature of revocation/expiry/rotation, not of local corruption. Report it as "the panel rejects the key" and state the exact owner action (mint a new client key with read + file + control scopes) — never "I have no key", and never "the panel is down".

Corroborate with the file history before blaming the current environment: compare the key bytes in the live `.env` against older `.env.bak-*` copies by short SHA-256, and check the `.env` mtime. Identical bytes across a recent mtime means the change touched something else and the key has been stable and is now refused — consistent with a panel-side revocation. Report key **names, lengths, prefixes and short hashes only**.

**Extract `.env` values in Python, not shell.** Nested quotes plus `tr -d` on a token reliably produce `unexpected EOF while looking for matching '`, and an unquoted value with a trailing `\r` silently changes the credential (a `.env` written on Windows yields `len=49` instead of `48`). Read `KEY=VALUE` in Python, `.strip().strip('"').strip("'")`, then pass the value to `curl` as a list argument — never rebuild it through command substitution.

### Wiring a second panel into a profile

`~/.hermes/profiles/<p>/config.yaml` is trust-gated against agent `patch`/`write_file`. Use `hermes -p <p> mcp add <name> --command ... --env KEY=VALUE ... --args <entrypoint>`; it runs live discovery and prompts `Enable all N tools? [Y/n/select]` — pipe `Y` for non-interactive. `mcp add` writes no `tools:` block, so prune afterwards with `hermes -p <p> config set mcp_servers.<name>.tools.include '[...]'` (JSON array as one argument). `hermes mcp configure` needs a real TTY and fails in agent shells. New tools appear only in a new session or after `/reload-mcp`.

## Venix/Hermes MCP routing lessons

- MCP effectors are injected by the configured MCP server name, not a generic `mcp` toolset. For the `pterodactyl` server, delegated sessions must include `pterodactyl` in their tool selection and call the exposed `mcp_pterodactyl_*` namespace.
- A `no_mcp` entry in `platform_toolsets.cli` disables every MCP server for CLI sessions. After changing profile configuration, run a fresh `hermes -p <profile> mcp test <server>` and a fresh delegated session; standalone discovery does not prove child-session exposure.
- Pterodactyl uploads require both `PTERODACTYL_LOCAL_UPLOAD_ROOTS` and an exact `PTERODACTYL_ALLOWED_SERVER_IDS` scope. Preflight discovery is not upload proof.
- An upload effector returning HTTP 500 is a hard upload-lane blocker. Do not delete old JARs, start a countdown, or restart after an upload failure. Retry only after fresh diagnosis; preserve pre-state.
- **A `200` from the upload host does not mean the file landed.** The wings multipart endpoint can return `200` for a body it did not persist, so the artifact is silently absent while every signal says success. Always follow the upload with `GET /files/list?directory=<dir>` and match the exact filename **and byte size**; if it is missing, retry the upload rather than reporting success, and never report a deploy as complete from the POST status alone. A repeated absence after retries is a real upload-lane fault to report, not something to paper over.
- Console-command acknowledgement is not command-output or player-count evidence. Player impact requires a separate authoritative read-back.
- A full world backup may be skipped only with explicit owner authorization; record `rollback_limited_to_existing_state` and never substitute a fake backup.

## Lazy references

The references preserve the detailed procedures moved out of this router. Load only the branch required; do not read the historical archive by default.

- `references/ops-baseline.md` — compact identity, player-safety, tool-selection, and evidence rules.
- `scripts/fleet_players.py` — read-only player roster probe: lists servers across every configured panel, sends `list` to running servers, parses `logs/latest.log` (both list layouts, Range→full-GET fallback), surfaces each echo's log clock so a stale count can be judged, and reports suspended/offline/skipped servers honestly. Use it instead of re-deriving the API calls when no MCP effector is exposed.
- `scripts/pterolib.py` — shared panel helpers (discovery, REST wrappers, server enumeration, table output) used by the fleet tools. Its `discover_panels()` reads the root `~/.hermes/config.yaml`, so it resolves panels only for the root deployment.
- `references/crash-triage.md` — crash signatures and diagnostic decision tree.
- `references/announced-restart.md` — warning cadence, save/kick/stop/start, stuck detection, and verification.
- `references/world-archive.md` — large-world archive, trim, transfer, integrity, and rollback.
- `references/cross-panel-migration.md` — full-install migration and swap gates.
- `references/fleet-operations.md` — multi-panel selectors, fleet wrapper, and re-poll discipline.
- `references/mod-deployment.md` — JAR metadata/dependencies, Java/loader compatibility, provenance, backup, upload, and boot gates.
- `references/modpack-deployment.md` — FTB/operator pack staging, parity boot, preservation, and swap.
- `references/moderation-and-permissions.md` — player moderation and LuckPerms verification.
- `references/watchdog-and-rollback.md` — watchdog, save cadence, item-loss diagnosis, and recovery.
- `references/local-panel-install.md` — same-host panel installation/admin path.
- `references/vg-panel-mysql-switch.md` — Luna-safe VG SQLite → existing panel MySQL switch.
- `references/player-kick-packet-triage.md` — post-join packet-encoding kicks caused by entity equipment or mutable NBT.
- `references/post-deploy-mod-online-verification.md` — proving a mod actually initialized after a deploy; per-mod "online" lines, the mixin-companion readiness rule (never judge from a missing `Mixing ... into ...` line), and the DB-mtime trap.
- `references/luckperms-fleet-configuration.md` — LuckPerms group/prefix fleet setup, plus the "is it actually loaded" boot-log evidence, reading expected groups out of the H2 store when the CLI is unavailable, and resolving `${VAR}` panel credentials in a read-only probe.
- `references/disk-usage-and-file-tree-walks.md` — disk accounting: backups live outside `disk_bytes` and the file root, recursive directory totals need a walk, panel rate limits silently drop subtrees, measuring depth/entry limits before choosing them, proxy-timeout budgets, and the listing-snapshot proof that a walk tool wrote nothing.
- `references/local-dev-copy.md` — complete local development copies: panel resolution, disk/data gates, safe profile-env parsing, idempotent mirroring, retry handling, fresh manifest verification, runtime-drift classification, and loopback-only dev configuration.

## Verification

Validate frontmatter, reference existence, current runtime tool precedence, secret boundaries, and the task-specific acceptance evidence. Do not call a process exit, worker report, panel `running` state, or script completion acceptance.
