# Secure external-review verification for VonixGuardian

Use when WeedMeister asks to review another agent/user's attachment, audit report, or improvement list for VG (especially with wording like "don't just agree" or "review securely").

## Ground rules

- Treat the attachment as claims, not truth. Reproduce/verify each material claim against local source and test output before endorsing it.
- Stay read-only unless explicitly asked to implement. Do not touch live servers, player accounts, LuckPerms/op state, production DBs, deploys, tags, or pushes.
- Avoid secret-bearing reads: do not print env/config/token/cert material. For VG reports, repo source/docs/tests are usually enough.
- Prefer current code + CHANGELOG over stale docs. If old docs contradict code, classify it as doc staleness, not a code defect.

## Review workflow

1. Load `vonixguardian-development` plus the general review skill if available.
2. Read the external report/attachment and extract concrete claims.
3. For each claim, gather direct evidence from source/tests/build output:
   - file path + line/function anchors;
   - command result when needed (`coreonly` tests/version checks are safe);
   - repo scans for cross-loader parity or mixin registration.
4. Classify findings explicitly:
   - **Confirmed** — current code/test output supports it.
   - **Risk, not current bug** — design/duplication/coverage gap, but no observed failure.
   - **Stale/overstated/wrong** — current code contradicts the claim.
   - **Missed finding** — independently discovered issue not in the report.
5. Prioritize missed/confirmed correctness and data-loss risks above polish. Be willing to demote confident-sounding external P1s when evidence does not support them.
6. Final answer should be concise: pass/fail summary, top confirmed issues, corrected claims, missed issues, and exact verification commands/results.

## VG-specific examples from a secure second-opinion review

- A report claimed mega-explosions overflow a single `target VARCHAR(4096)` row. Current code contradicted that: `ExplosionJoinWorker` chunks explosion affected lists (`MAX_ENTRIES_PER_CHUNK`, `MAX_JOIN_CHARS`) and submits multiple `EXPLOSION` rows. Correct classification: schema width remains relevant, but the single-row 250KB overflow claim is stale/overstated.
- A report claimed `rollback.explosionSupplementalReach` was unbounded via config. Current `GuardianConfig.validate()` caps it at `<= 1024`; however `RollbackEngine.setExplosionSupplementalReach(int)` only rejects negatives. Correct classification: defense-in-depth setter mismatch, not broad operator config footgun.
- Independent missed P1 found: loader cells pass reusable `ThreadLocal<ExplosionScratch>` arrays to the async `ExplosionJoinWorker`; `submit()` snapshots references instead of copying valid ranges. Future reviews should check async worker boundaries for aliasing whenever loader code reuses scratch buffers.

## Useful safe checks

- `./gradlew -PbuildProfile=coreonly -q printVersion`
- `./gradlew -PbuildProfile=coreonly :core:test --console=plain`
- Parse `**/build/test-results/test/TEST-*.xml` for total tests/failures.
- Scan `mc-*/**/src/test/java/**/*Test.java` to measure loader test coverage.
- Scan `mc-*/**/src/main/resources/*mixins*.json` and compare to mixin source files when reviewing mixin registration claims.
