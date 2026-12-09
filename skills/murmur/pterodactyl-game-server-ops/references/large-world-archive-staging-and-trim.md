# Large-world archive staging, verification, and trim

Use for Minecraft world archives ≳4 GiB, NFS-backed storage, or an `InhabitedTime` trim/release.

## Canonical topology

1. Keep the source/panel archive and the private storage copy immutable.
2. Use a fast local filesystem for hashing, tar validation, extraction, and MCASelector. Prefer the storage host's local `/srv/...` path over the Hermes NFS client `/mnt/vonix-storage/...` for long CPU/IO jobs. If the current host has local scratch and enough capacity, transform there, then copy only the new verified candidate to VonixStorage.
3. Every transformation produces a new world tree, archive, sidecar, and reports. Never overwrite/delete the original.

Capacity rule: archive + extracted world + temporary/package space must fit on the transform host. If not, stop with a capacity blocker; do not fall back to NFS by default.

## Safe remote execution

- Write scripts to files; syntax-check them.
- Copy with `scp`, then invoke explicitly: `ssh host 'python3 /absolute/script.py'` or `bash /absolute/script.sh`.
- Avoid nested quote-heavy SSH/Python/heredoc one-liners, especially with spaces in paths.
- Run long jobs under `systemd-run --user --collect`, `tmux`, or controlled `nohup` with PID, log, heartbeat, and atomic report paths. SSH exit 0 proves only the launcher ran.
- Read back report, exit code, process state, and artifact `stat` separately. Remove stale PIDs and `.part` reports before retrying.
- Reports: write `<report>.part`, flush/fsync when practical, then rename. Stale, partial, or candidate-mismatched evidence fails closed.

## Archive gates

Run serially and record fresh candidate-bound evidence:

1. **Sidecar:** archive and sidecar exist; exact expected size; one valid 64-hex SHA-256 line; filename/path match; no placeholder.
2. **Hash:** run `sha256sum --check <sidecar>` against the archive on the host's local filesystem. Do not accept a worker-supplied hash or NFS-client-only hash.
3. **Structure:** run a complete `tar -tzf <archive> >/dev/null` or full-reader pass; record exit code, size, and member count only. Never pipe to `head` (early pipe close returns 141).
4. **Acceptance:** exact same archive size plus passing sidecar/hash/structure gates. Byte count alone is insufficient.

If a long job stalls on NFS, stop it, clean only that task's stale process/report, and move the job to local disk. Use `E-NFS-LONGJOB`; do not reinterpret SSH 255 as corruption without a completed gate report.

## Extract and MCASelector

Only extract after the archive gates pass. Prefer streaming the existing panel archive to local scratch over downloading tens of thousands of small files. Probe `java` and a compatible MCASelector JAR/CLI before extraction; missing Java/tool is `E-MCASELECTOR`, not permission to invent a replacement.

Use direct query deletion for each dimension with a `region/` directory:

```bash
java -jar mcaselector.jar --mode delete \
  --world "$DIM" --query 'InhabitedTime < "15 minutes"' \
  --process-threads 4 --write-threads 2
```

Fifteen minutes is **18,000 ticks**. Cover overworld, `DIM-1`, `DIM1`, and custom dimensions under `dimensions/<namespace>/<dimension>`.

Never mutate the only copy. Use a new output tree or a verified working copy and retain the original archive.

## Post-trim proof and packaging

Selection CSVs are not proof: they may include empty/deleted chunk slots. Verify **present chunks only** by reading Anvil location headers and chunk NBT `InhabitedTime`. Per dimension record present count, below-threshold count, min/max, and empty/zero-length region anomalies separately. Any present chunk below 18,000 ticks is a failed gate or explicit owner decision.

Package a new archive, create a new sidecar from a fresh hash, run the complete structure/read-back gates again, and only then transfer the candidate to private VonixStorage. Publication, messaging, DNS, server start, and other effects remain separately authorized.

## Failure codes

- `E-NFS-LONGJOB`: long hash/tar/extract on NFS client; move to local disk.
- `E-REMOTE-EXEC`: script ran on the wrong host or SSH ended before completion; discard evidence.
- `E-EVIDENCE`: missing, stale, partial, scope/size/candidate-mismatched report.
- `E-MCASELECTOR`: Java/CLI unavailable or headless behavior unproven.
- `E-CAPACITY`: insufficient local transform space.
