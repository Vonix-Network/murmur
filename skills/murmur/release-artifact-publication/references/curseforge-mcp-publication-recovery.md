# CurseForge MCP publication recovery

Use this reference when a verified Minecraft release is uploaded through a local, owner-controlled CurseForge stdio MCP and the route fails at trust, filename validation, metadata validation, or remote read-back.

## Contract

Keep candidate acceptance, Hermes trust configuration, external file creation, and public visibility as separate states. Publish only the exact accepted artifact set. Never use `*-all.jar`, sources, slim, shadow, or dev classifiers as primary release files.

## Safe sequence

1. **Freeze the packet.** Pin source commit/tree, artifact manifest, final filenames, sizes, SHA-256 values, release version, matrix cells, project ID, and owner effect authority. Stage only the allowlisted primary JARs under the MCP's configured upload root. Read back the staged set and require exact filename, size, and digest equality before the write.
2. **Inspect the local MCP.** Verify the root-owned entrypoint, mode/hash, imports and process surface, exact `initialize`/`list-tools` inventory, project-ID allowlist, upload-root allowlist, batch/file-size limits, credential-key presence only, and audit path. Never print or copy token values.
3. **Resolve trust correctly.** Hermes supports `trust: full` and `trust: untrusted`; `trusted` is invalid and fails closed to `untrusted`. Use `full` only for a fully inspected, owner-controlled server when the owner-authorized write boundary is intentionally enabled. Otherwise keep `untrusted` and use the standard approval surface. Trust is captured at MCP discovery, so a YAML edit alone does not change an already-running gateway. Activate through a supported reload from a separate process; never self-restart the gateway, use `--yolo`, one-shot approval bypasses, or a direct CurseForge API call.
4. **Repair stale filename policy narrowly.** If the MCP rejects a valid final release name because its regex still expects an older version, patch only the project-specific allowlist to accept the exact final version and explicitly remove any `-all` alternative. Preserve a source backup without secrets, run syntax/compile checks, and test at least: exact final name accepted, `-all` rejected, and older release name rejected. Refresh the MCP child before uploading.
5. **Resolve CurseForge metadata from the live catalog.** Minecraft, loader, and environment values may belong to different dependency groups, and the upload API may reject a mixed `gameVersions` array with `1009` even when every individual ID exists. Determine whether the target route expects `gameVersionIds` or `gameVersionNames`, then use exact live catalog values in the field shape the project contract accepts. For a client/server mod, include the exact Minecraft version, loader, and `Client`/`Server` environment values only through that confirmed representation. If the API returns `1009` or an environment-group error such as `1021`, do not retry unchanged; preserve the response, issue a metadata successor, and run a fresh dry-run or single canary before the remaining batch.
6. **Upload once, bounded.** Use the approved MCP upload tool with `dry_run=false`, explicit project ID, explicit final display name/changelog, exact release type, explicit manual-release setting, and the frozen file list. Preserve every returned file ID, filename, size, and local SHA-256. Interpret `isMarkedForManualRelease=true` as file creation held for moderation/manual release, never as public publication. Do not retry a file that already returned an ID or re-upload it to alter the manual-release flag; continue only with an exact remaining set if a partial batch occurs.
7. **Read back honestly.** Independently query each returned file/project through an approved read-only route when available. Verify project identity, file name, version/loader/environment metadata, release/moderation state, and remote hash where exposed. A processing, moderation, manual-release, or 404 public-page state is not public availability. If the platform web/download surface returns HTTP 403 and the MCP has no file/project read tool, report `FILE_CREATION_ACCEPTED_PUBLIC_READBACK_BLOCKED`; do not infer public visibility and do not re-upload.
8. **Record evidence.** Store the final IDs and the distinction between API file creation, processing/moderation, public-page visibility, and public download availability. Keep runtime activation and production database effects explicitly `NOT_RUN` unless separately authorized and evidenced.

## Reusable failure signatures

- `trust: untrusted` approval rejection: verify the owner-facing approval surface first; if the local server is intentionally controlled and the exact write boundary is authorized, promote to `full`, reload the gateway, and verify fresh MCP discovery.
- `JAR filename must match ...`: inspect the MCP's project-specific regex before changing the artifact. Never rename the artifact to satisfy a stale gate; update the gate to the exact accepted final filename and keep classifier rejection.
- `CurseForge HTTP 400 ... invalid dependency` or `1009`: one or more submitted version values belong to an incompatible dependency group or were placed in the wrong metadata field. Re-resolve the live catalog and target contract; do not substitute nearby IDs or mix groups in one `gameVersions` array.
- `CurseForge HTTP 400 ... environment group` or `1021`: the submitted representation lacks a required environment-group value. Issue a metadata successor and confirm the exact accepted field shape before retrying.
- `game_version_names` passes dry-run but fails on actual upload with 1021/1009: always use `game_version_ids` (integer array). Names are validated structurally in dry-run but rejected by the CurseForge API during real upload.
- Public CurseForge page/download `HTTP 403`: preserve returned IDs and API/audit evidence, mark public read-back blocked, and stop duplicate retries.

## Upload root and MCP server restart

- The MCP server resolves symlinks and checks the real path against `CURSEFORGE_ALLOWED_UPLOAD_ROOTS`. Symlinks under an allowed root that point outside are rejected. Copy files directly into an allowed root directory.
- After editing the filename regex in `/opt/curseforge-mcp/server.py` or changing `CURSEFORGE_ALLOWED_UPLOAD_ROOTS` in config, kill all MCP server instances (`pkill -f "curseforge-mcp/server.py"`) and wait for Hermes to respawn them. Running instances retain the old regex/config.
- `hermes config set` may append a duplicate key at the end of the file rather than updating the existing env block entry. Verify with grep and fix manually if needed. A gateway restart propagates config to MCP env vars but cannot run from inside the gateway process.
- If the injected gateway worker still has stale environment after the supported reload, do not bypass the stale tool with raw HTTP. Launch the same inspected root-owned MCP entrypoint through a fresh local stdio client, load credentials only from the protected secret path, set the exact allowlists explicitly, and require the normal dry-run, audit, and exact-ID readback gates. Treat this as a route-refresh fallback, not a new provider integration.

## Evidence fields

Record: candidate/pin digest; source commit/tree; artifact manifest digest; staging root; exact file list; forbidden-classifier count; MCP source hash; trust value and activation timestamp/process identity; metadata IDs; upload IDs; local hashes/sizes; audit path; read-back route/result; blockers; and effects actually performed.
