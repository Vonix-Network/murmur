# World archive and trim

Use for large-world archives, NFS-backed storage, MCASelector/InhabitedTime trim, or world replacement. Keep the live original immutable. Confirm source identity and stopped state; create and read back a rollback archive before transformation. Work on approved fast local scratch, not an unsafe NFS transform path.

Require source/target manifests, hashes or archive integrity, present-chunk verification after deletion, transfer read-back, and post-boot world/readiness evidence. Never delete the original or publish the transformed candidate before acceptance.

## Pterodactyl file-manager archive gate

- Treat `feature_limits.backups=0` as “no panel backup slot,” not as permission to skip the owner-requested world archive. For a bounded update, archive the stopped `world` directory through the panel file-manager compression route and retain the original world.
- Confirm authoritative `offline` before `POST /files/compress` with the stopped world path. Record the pre-existing root archive names so the new output can be identified exactly.
- Treat the HTTP response as request/transport evidence only. Re-list the root until a new archive appears; poll its byte size and `modified_at`. Record monotonic size growth when the panel exposes intermediate sizes; if the compression route publishes the final-size file immediately, record that growth was not observable and require a nonzero size plus both fields to remain stable across at least three polls before continuing.
- The Pterodactyl compression route normally emits a server-side `.tar.gz`, even when the owner informally says "zip". Identify and report the actual archive format/path; never rename a tarball to `.zip` or claim ZIP integrity. For archives larger than local disk or bounded readback capacity, retain them remotely and use stable remote size/mtime as the completion gate; explicitly report that a local hash/integrity read was not performed rather than downloading a partial local copy.
- If the archive never appears, remains zero/truncated, or does not stabilize, fail closed: do not swap artifacts or announce recovery. Report the archive path, final size, growth/stability observations, and remaining rollback scope.
- When feasible, perform signed read-back plus local archive-integrity verification; never delete the original world or a fresh archive during the same maintenance window.

Detailed branch: `references/mcaselector-terrain-update-trim.md` and `references/large-world-archive-staging-and-trim.md`.
