# Verifier artifact readback and out-of-band drift

Use this reference after an independent verifier, before a material skill/library promotion, or when a post-apply closure finds live drift outside the approved delta.

## 1. Prove the verdict, not just process completion

1. Bind the verifier to the exact frozen candidate pin, manifest, and allowed-path set.
2. At the terminal boundary, read the durable output artifact named by the verifier command.
3. Parse the expected verdict schema and verify candidate identity, changed paths, scope, invariants, blockers, and effect disposition.
4. Treat these as **no verdict** until the artifact is parsed: exit code `0`, a worker claim, non-empty stdout, a sidecar such as `CODEX_EXIT=0`, a progress envelope, a truncated read, or a log that was not inspected to the verdict boundary.
5. If the artifact is large, page it from disk or parse it with a secret-safe helper. Emit only verdict metadata, never raw credential-bearing content or unrestricted log lines.

## 2. Recheck freshness before promotion

1. Freeze the candidate and its manifest; stop writers.
2. Immediately before the write, hash every acceptance-relevant path in the scope, not only the intended changed file.
3. If any path differs from the frozen baseline, stop promotion against that pin. Preserve the live change, record the exact path/hash drift, and create a successor pin with the current live state as its new baseline. Do not silently merge, revert, or absorb the drift.
4. Rerun deterministic gates and the independent verifier for the successor before seeking approval.

## 3. If drift is discovered after a scoped apply

1. Do not revert the drift unless separately authorized; first prove the apply write scope excluded it.
2. Independently verify the approved target equals the pinned candidate, the backup equals the pre-write target, and the stored diff equals the observed target diff.
3. Run fresh catalog and prompt-assembly checks. A matching enabled count alone is insufficient: confirm the exact target name/path and loaded body size or digest.
4. Report two statuses: targeted apply/readback closure and full candidate-tree closure. Do not call the latter `PASS` while manifested unchanged paths remain out of pin.
5. Record a receipt containing candidate pin, target/backup hashes, diff identity, catalog/prompt results, drift path and line range, preservation disposition, external effects, and whether a gateway restart occurred.

## 4. Runtime boundary

Fresh CLI/catalog/prompt assembly proves what a new process can load. It does not prove that an already-running gateway discarded a cached system prompt. Keep file/application verification separate from restart authority and runtime health; claim cache refresh only after a separately authorized restart and fresh session read-back.

## Done when

- The exact verdict artifact is parsed and candidate-bound.
- Pre-write freshness gates pass, or a successor pin is created.
- Any post-apply drift is preserved and separately reported.
- Target, backup, diff, catalog, prompt assembly, and runtime/restart boundaries are read back with no unsupported acceptance claim.
