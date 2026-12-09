# Read-only verifier versus host NFS namespace

Use this reference when an archive-first cleanup needs an independent read-only verifier and the verifier reports different mount flags from the parent host.

## Safe sequence

1. Freeze an exact source-path allowlist, destination path, entry inventory, and protected-path list. Treat a dirty checkout, untracked source, runtime data, and generated evidence as valuable until copied and verified.
2. In the parent host namespace, record `findmnt` target/source/filesystem/options, `df -B1` capacity, destination absence, and process/service/static-reference checks.
3. Run one reversible host-side destination probe in a unique path: create a small marker, read it back and compare, remove it, and verify absence. This proves the parent execution path can write/read/delete on the mount; it does not authorize source removal by itself.
4. Do not ask a read-only verifier to perform a write probe. A read-only sandbox may present the same NFS mount as `ro` even when the host mount is `rw`; a sandbox-denied write is not proof that the NFS export is read-only.
5. Give the verifier the fresh parent-owned probe evidence and ask it to inspect the exact pin, source scope, protected exclusions, static live references, and copy → read-back → exact-delete boundary. Record verifier inability to see the host namespace as `UNAVAILABLE`, not as a confirmed storage failure.
6. If independent evidence remains conflicting or the verifier cannot distinguish its sandbox namespace from the host namespace, fail closed for the archive and delete effects. Do not remount, retry broadly, or delete locally to work around the conflict. Resume only with a verifier route that sees the host namespace or an explicitly approved alternative evidence path.

## Successor and scope correction

If the independent verifier identifies an unrelated version, candidate, runtime, or Hermes control-plane evidence inside the pin, do not edit the pin in place. Protect the excluded path, issue a successor pin with a new candidate ID and destination, regenerate the parent preflight, and obtain a fresh independent review. Keep the prior review as superseded provenance.

## Post-copy gate

After a fresh review passes, copy with an exact allowlist—not `mv` or a broad glob. Independently read back the destination archive or tree by entry count, byte totals, file types, and hashes. Only then use the separately authorized exact source allowlist for deletion. Recheck protected paths and `df` after deletion.
