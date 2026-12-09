# VonixGuardian multiloader inventory candidate loop

Use this reference for evidence-gated Minecraft mod candidates that change inventory capture/replay, rollback ordering, schema, or shared core code across multiple loader/version cells.

## Candidate identity

1. Freeze a successor pin before material edits. Any source, test, migration, bridge, mixin, documentation, support-file, generated-file, or artifact change creates a successor candidate; never silently refresh an earlier pin.
2. Build the source manifest from the complete candidate source tree, including untracked files, while excluding `.git`, Gradle caches, and build outputs. Record path, size, and SHA-256 for every file.
3. Build a canonical artifact manifest for exactly one release artifact per supported cell. Exclude Forge `-all.jar` intermediates unless they are explicitly the release artifact. Record ZIP integrity, nested dependency entries, mixin-class presence, size, and SHA-256.
4. Re-read manifest hashes with `sha256sum`; do not rely only on an in-process digest. `git diff --check` is a separate gate.

## Inventory/NBT review invariants

- Persisted replay payload and comparison payload are different values. Full NBT must retain quantity fields; comparison NBT may remove `Count`/`count` so quantity-only changes do not become metadata changes.
- Store exact player-inventory slot identity as a nullable schema field. Propagate it through the action model, builder/reset, event API, queue/quarantine frames, JDBC INSERT, full/display projections, row mapping, migration, nine bridges, nine mixins, and nine loader mutators.
- Use exact-slot, metadata/component-aware preflight for add/remove. Reject missing/negative/out-of-range slots, offline players, missing full replay NBT, mismatched metadata, insufficient quantity, and insufficient capacity before mutation.
- When an old-to-new replacement emits `WITHDRAW(old)` plus `DEPOSIT(new)`, restore must process inventory positions oldest-first while preserving non-inventory world ordering. Test both ordinary and streaming plan builders, including inventory rows separated by unrelated world rows.
- Do not treat row-level success as replacement-pair atomicity. Explicitly audit producer admission, queue behavior, sink batching, partial completion marking, and compensation/dependency behavior. If pair atomicity is not proven, keep the candidate rejected.

## Gates and review

- Run focused delta/NBT/slot/migration/rollback tests first, then the complete core suite, then all supported loader cells after any shared core or bridge/mixin change.
- A disposable runtime must use `online-mode=false`, a non-production port/path, the exact final artifact, and read-back of schema migration, mod online/bootstrap, command registration, `Done`, and shutdown. A handled reflection warning is not equivalent to successful startup; classify it separately.
- Independent review must inspect the exact successor pin and manifests after the final build. The verifier is read-only and fresh; worker output, process exit, or stale verdict files are not evidence.
- Give the verifier explicit source enumeration such as `rg --files mc-1.18.2 mc-1.19.2 mc-1.20.1 mc-1.21.1 mc-26.1`; avoid unsupported `**` glob assumptions that can silently produce an empty review.
- Review the exact CoreProtect v24.0 reference tree separately. Passing local tests does not establish complete CoreProtect parity; track ender-chest/API/network-debug/integration gaps explicitly.
- Documentation is candidate evidence too: reconcile README, schema/database guide, changelog, CoreProtect comparison, and candidate report with the final source behavior before acceptance.

## Known acceptance blockers to check explicitly

Pair-atomic inventory replacement, producer capture before a mutation has definitely completed, post-mutation exception compensation, incomplete streaming-builder coverage, stale docs, and unproven CoreProtect v24 parity are independent blockers. Do not collapse them into one generic "tests passed" claim.
