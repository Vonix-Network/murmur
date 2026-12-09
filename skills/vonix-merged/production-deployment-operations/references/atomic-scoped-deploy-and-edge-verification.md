# Atomic Scoped Deploy and Edge Verification

Use this reference when a reviewed candidate must be activated in a production service that runs from an editable source tree and/or serves a static site through a CDN.

## Preconditions

- A named owner has authorized the production effect.
- The candidate pin, independent verdict, accepted path list, and generated-artifact digest are available.
- The live service topology is known. Record the systemd/container identity, working directory, proxy root, service user/group, PID/start time, and baseline user-path status before mutation.
- Scope is explicit. Do not deploy a whole candidate mirror into a dirty live tree.

## Live editable-tree procedure

1. Compare only the active code subtree, not the whole repository. A dry-run checksum comparison such as `rsync -rcn --checksum --itemize-changes` is useful, but narrow it to the service source subtree and exclude data, uploads, dependencies, caches, archives, and generated output. Whole-tree output can be dominated by unrelated worktrees/backups and obscure the real runtime delta.
2. Confirm that the live source differs from the candidate only at the accepted runtime paths. If unrelated active-code differences exist, stop or obtain explicit whole-tree deployment authority.
3. Back up each replaced source file and the complete currently served static directory. Prefer root-only backup directories, archive-relative paths, verified archive entry counts, and read-back hashes of archive contents.
4. Stage candidate files inside the target filesystem with the original owner/group and mode. Hash staged files against the candidate before changing active names. Run language syntax checks and the installed aggregate reverse-proxy config test before the cutover.
5. Atomically rename staged files into place with same-filesystem `mv -T`. For a static tree under an unchanged nginx root, rename the old directory to a unique rollback directory, then rename the prepared directory to the active name. Do not reload nginx merely for a root-preserving directory swap.
6. Read back every active hash and the canonical static-tree digest before restarting the backend. If any read-back fails, stop and restore from the verified backup; do not restart a partially applied service.

## Restart and runtime gate

After active-path read-back passes, restart the named service. Verify all of:

- `ActiveState=active` and `SubState=running`;
- a fresh `MainPID`/start timestamp and successful `ExecMainStatus`;
- no restart loop (`NRestarts` remains stable);
- startup logs show database/dependency readiness and the relevant sampler/worker startup;
- public/admin path probes return the expected status codes;
- a fresh read-only database probe shows the expected new sampler rows when the service is an observer/sampler.

Do not print unredacted journals or environment values. Sanitize logs if inspecting them for startup evidence.

## Edge verification

A local static-tree hash proves only local activation. Verify a newly hashed asset through the public hostname:

```text
curl --fail --silent --show-error --compressed \
  https://public.example/_astro/<new-hash-named-asset>.js \
  -o /tmp/edge-asset.js
sha256sum /tmp/edge-asset.js /path/to/active/dist/_astro/<same-asset>.js
```

If CDN/edge behavior is ambiguous, repeat with `curl --resolve public.example:443:<origin-ip>` and compare edge versus origin. Use a cache-busting query only as a diagnostic; do not call a cache purge or alter CDN control-plane state unless that effect is separately authorized. HTTP 200, `cf-cache-status`, or a healthy page alone does not prove the accepted artifact is being served.

Verify the user-facing route itself, but prefer an exact content-hash comparison on a new fingerprinted asset because HTML may be transformed by a CDN or contain dynamic/runtime markup.

## Health-route trap

Do not assume `/health` is the service JSON health endpoint. In a mixed static/API deployment it can be an SPA fallback or an unrelated route. Inspect the app route mount and test the actual readiness/admin path. An unauthenticated admin health route returning 401 can be expected; a 200 HTML response must not be recorded as JSON readiness evidence.

## Rollback record

Keep a durable deployment record with:

- owner authorization and timestamp;
- candidate ID/pin and exact activated hashes;
- static artifact byte count/file count/tree digest;
- service PID/start/status evidence;
- public edge asset hashes and route status codes;
- database/DNS/CDN effects explicitly withheld;
- exact backup archive paths and static rollback directory;
- any non-blocking inherited warnings.

Retain the static rollback directory and source archives until the owner accepts cleanup. Historical analytics samples are not retroactively repaired unless a separate, reviewed backfill is authorized.

## Validated Venary example

The 2026-08-16 Venary activation used this pattern successfully:

- backend unit: `venary.service`;
- runtime tree: `/var/www/VenaryService`;
- public static root: `/var/www/VonixNetworkHome-v13-work/dist`;
- five accepted backend files plus two accepted public source files were staged and atomically swapped;
- `venary.service` restarted with `active/running`, `ExecMainStatus=0`, and `NRestarts=0`;
- fresh `uptime_history` rows appeared for seven servers after restart;
- fingerprinted `mcApi` and `ServerDetail` assets fetched from the public edge matched their active local SHA-256 values;
- verified backups remained under `/var/backups/venary-mc-analytics-20260816T031302Z/` with a same-filesystem static rollback directory.
