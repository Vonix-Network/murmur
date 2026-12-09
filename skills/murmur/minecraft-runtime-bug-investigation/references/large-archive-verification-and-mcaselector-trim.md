# Large archive verification and MCASelector trim

Use this reference for Minecraft world archives of several GB or more, especially on VonixStorage/NFS with an `InhabitedTime` trim.

- Treat the operation as evidence-gated R3/R4 work: preserve the original, keep the server offline, separate candidate work from acceptance, and never publish from worker prose.
- Prefer the storage host's local `/srv/vonix/...` path for hashing, tar validation, and extraction; avoid heavy jobs through the Hermes host's `/mnt/vonix-storage/...` NFS client when a local export path exists.
- Write scripts to files, syntax-check, `scp` them, and invoke them explicitly as `python3 /absolute/script.py` or `/absolute/script.sh` over SSH. Avoid quote-heavy SSH one-liners and nested heredocs.
- Keep dedicated host-local scratch, logs, PID/heartbeat files, and atomic `.part`→report JSON files. Log only sizes, counts, booleans, exit codes, durations, and error types; never archive contents, signed URLs, credentials, or env values.
- Never pipe `tar -tzf` into `head`; exit 141 is not complete validation.

## Verification

1. Verify panel identity and offline state; pin archive path and expected size.
2. Check sidecar structure: one SHA-256 line, valid digest/path, exact size match. Sidecar presence is not correctness.
3. Run `sha256sum --check <sidecar>` on the storage host's local export path using a persistent host-side runner (systemd/tmux/controlled nohup), with PID/log/report. Do not duplicate jobs. SSH 255 is transport/reporting failure, not a hash verdict.
4. Separately run complete `tar -tzf <archive> >/dev/null`; optionally count members without printing names. Accept only a durable report produced after completion.
5. If source parity is required, acquire the signed URL locally and pipe it directly to a remote verifier. The verifier streams bytes and compares count/SHA-256 to the sidecar without printing the URL. A failed signed-URL transport is not an archive verdict.
6. Re-read reports and process state from a separate read-only execution. Size match alone, sidecar presence, exit status, timeout, worker prose, or a running process are insufficient.

## Trim

- Do not trim until integrity and structural gates pass.
- Extract to new fast local storage; never mutate the only archive.
- Probe Java and a verified headless-capable MCASelector version first. Missing tooling is a blocker, not permission to substitute an unverified script.
- Apply direct query deletion for the approved 15-minute threshold across overworld, Nether, End, and custom dimensions with region files.
- Verify present chunks via MCA location headers and chunk NBT `InhabitedTime`; selection CSV size is not proof because empty/deleted slots may be included. Report present counts, below-threshold counts, min/max values, and anomalies by dimension.
- If a Chunky inhabited-time trim returns zero unexpectedly, independently compare the exact reader against real chunk NBT before changing the threshold or selector. In Minecraft 1.18.2, `xPos`, `zPos`, and `InhabitedTime` are stored under the root `Level` compound; a root-only filtered reader can classify every valid chunk as unreadable and produce a safe zero-deletion result. Test both a real-format nested-`Level` fixture and the exact built/deployed JAR, then re-read the region counts before authorizing another trim.
- Convert thresholds explicitly: 3 minutes is 3,600 ticks; use 3,599 for strictly less than three minutes when the comparison includes equality, and 3,600 for three minutes or less.
- When replacing a server-side reader JAR, stop/confirm process absence, preserve the current JAR as a hash-verified rollback backup, install the accepted artifact atomically, and read back path/size/hash/owner/mode. Do not conflate replacement with server activation or world trimming.
- Package under a new name, create a new sidecar, and run fresh structural/read-back gates. Never overwrite the original.

## Corrections

- `ssh host 'chmod ...'` followed by a bare local script invocation executes locally; keep the full invocation inside SSH.
- After `scp`, explicitly chmod remotely, then invoke remotely with interpreter/path.
- Replace nested `python3 -c`/heredocs with script files and absolute paths.
- For apparent NFS hangs, stop duplicates, inspect the actual host process/filesystem, and rerun once on the export server's local path with persistent evidence.
- Keep signed-URL acquisition/use in one local-to-remote pipeline; never put it in a prompt or command echo.

Return a sanitized candidate packet: status, private artifact path, size, report paths, gate outcomes, commands/exit codes, blockers, observed effects, and an explicit statement that candidate completion is not acceptance/publication authority.
