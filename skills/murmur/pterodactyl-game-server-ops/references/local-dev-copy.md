# Complete local development copies

Use this branch when the owner wants a full local working copy of one Pterodactyl-backed Minecraft server without changing the live server.

## Procedure

1. **Resolve the live identity before touching local paths.** List `/api/client` on every configured panel and match the exact `attributes.identifier`. Record panel, display name, node, allocation, loader/Minecraft identity when available, `resources.disk_bytes`, and `feature_limits.backups`; display names and cached ID maps are not authoritative. Print only secret names/state, never keys or signed URLs.
2. **Classify the snapshot.** A running-source mirror is a hot snapshot: it can be complete by path while `logs/`, `world/`, player data, and databases change during transfer. Do not stop or announce maintenance merely to make a dev copy unless the owner explicitly wants a coherent save-state snapshot. If coherence is required, use the approved save/stop/offline gate first. A local mirror is not a Pterodactyl backup.
3. **Check local capacity and destination ownership.** Compare available space with the live `disk_bytes` plus working headroom for downloads, logs, and metadata. Choose an explicit destination under the owner's local development root; refuse to overwrite an existing tree unless the owner requested a resume or replacement. Create it with mode `0700` when it contains world/player/config data.
4. **Load credentials without sourcing the profile file.** Parse `KEY=VALUE` lines in a bounded Python process, trim only surrounding quotes, and pass values through the child environment. Never use `source`, shell interpolation, or command output that can expose a token.
5. **Mirror idempotently.** Use the existing `vonix-network/scripts/mirror_ptero_dir.py` with `PTERO_SID=<identifier>` and the resolved panel variables, redirecting output to a destination-local evidence log. Its same-size skip optimization is useful for resume, but its `DONE` line and exit code are not acceptance evidence.
6. **Close the transfer gate.** Inspect the evidence log for every `SKIP`, traceback, HTTP error, and final `DONE`. If any file was skipped, retry only the missing paths with a fresh signed download URL; use `curl --http1.1` for signed Wings downloads when the default HTTP/2 transport fails. Do not report the mirror complete while any source path is absent.
7. **Independently verify the fresh manifest.** Walk the live tree again through `/files/list`, compare the complete relative path set and file sizes with the local payload, and report missing, extra, and size-mismatched paths separately. Treat size drift in logs, `world/level.dat*`, player data, caches, and other runtime outputs as hot-snapshot drift; do not hide it as an exact clone. For static launch files, configs, and JARs, hash or byte-compare when the task requires binary identity.
8. **Make the copy locally safe before calling it a dev copy.** Preserve the mirrored `server.properties` as a source copy, then set the working properties to `server-ip=127.0.0.1` and a distinct local `server-port` (and `query.port` if query is enabled). Set `online-mode=false` only when the local offline-auth model is intentional and report that change; keep RCON disabled unless explicitly needed. Never leave a copied server bound to `0.0.0.0` or the production allocation.
9. **Read back the artifact.** Verify destination mode, required roots (`world`, `mods`, `config`, `libraries`, startup files, and player data), launcher/archive integrity, local safety properties, and the final path manifest. Write a short local README with source identity, snapshot limitations, verification counts, local-only changes, and `EFFECTS=NOT_PERFORMED`.

## Acceptance report

Report:

- exact panel/server identity and destination path;
- remote and local payload file counts/bytes;
- missing and extra path counts;
- static-artifact verification and runtime-drift classification;
- local bind/port/auth changes and source-property preservation;
- whether the source was left running and whether any player/public/live effect occurred;
- explicit statement that the result is a development snapshot, not a backup or rollback artifact.

## Pitfalls

- **Do not accept `exit 0` or `DONE` when the mirror log contains `SKIP`** — the helper records per-file failures and still reaches its terminal line.
- **Do not require byte equality for a hot world mirror** — the source can legitimately mutate `latest.log`, `level.dat`, player data, and databases between the remote listing and download.
- **Do not retry a failed signed download with the same URL forever** — signed URLs can expire or fail at the transport layer; obtain a new URL and force HTTP/1.1 before classifying the lane as blocked.
- **Do not call a local copy a backup because it has a complete path manifest** — a hot mirror lacks transactional save consistency and the source panel may have zero backup slots.
- **Do not bind a dev copy to the production port or wildcard address** — an offline-auth clone can collide with the live service or become reachable by unintended clients.
