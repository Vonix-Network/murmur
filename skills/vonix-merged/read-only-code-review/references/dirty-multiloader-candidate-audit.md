# Dirty Multi-Loader Candidate Audit

Use this reference when auditing a pinned repository whose candidate is intentionally an uncommitted dirty worktree, especially a multi-version Minecraft/mod repository.

## Candidate identity

1. Read the pin manifest and record repository root, base commit, upstream, published/tag commit, candidate policy, changed paths, and declared digest.
2. Verify `git rev-parse HEAD` equals the manifest base commit.
3. Capture before-state with:
   - `git status --short --branch`
   - `git diff --name-only`
   - `git diff --stat`
   - `git diff --check`
4. Do not assume a manifest's self-reported SHA-256 is reproducible. Test the producer's documented canonicalization if supplied. If absent, test the clearly defined candidate payload variants only; do not silently invent a canonical form. A digest over an object containing its own digest is circular unless the producer specifies a fixed-point or field-exclusion rule.
5. For a dirty candidate, require one of:
   - an independently specified digest over the candidate patch/archive;
   - an immutable archive whose bytes are hashed and whose manifest is hashed separately;
   - a trusted external candidate packet that binds base commit + exact diff/tree.
   A matching base commit alone identifies only the clean parent, not the dirty candidate.
6. Re-run the same status/diff checks after review and require identical path sets and no new modifications.

## Cross-cell surface matrix

Create a table with one row per loader/version cell. For each row, check:

- command registration and aliases;
- permission gates;
- suggestion providers;
- event submitter callsites;
- mixin/resource registration;
- PreLog/native bridge wiring;
- Java compile result;
- final artifact build result;
- artifact contents.

Use source search to collect the actual `submitXxx` method names per cell. Do not infer parity from a single representative cell or from a shared interface.

## Evidence classes

Label every claim as one of:

- **Structural:** source symbol, registration, static contract, mirrored-cell text parity.
- **Unit/integration:** test executed successfully, with the test's backend/fixture scope stated.
- **Build/package:** compile or build succeeded; inspect the resulting jar when packaging matters.
- **Live runtime:** a real server/loader/database/API was exercised and observed.
- **External blocker:** live proof was not possible because a real external dependency or environment was unavailable.

Never promote structural or unit evidence to live-runtime proof.

## Commands and major features

Trace each user-visible command from registration to handler and result:

`help`, `status`, `reload`, `consumer`, `inspect`, `lookup`, `near`, `rollback`, `restore`, `undo`, `purge`, `migrate-db`, `teleport`, `give`.

Check the full path for:

- argument capture and greedy-string behavior;
- parser context and default world/position;
- radius/time safety bounds;
- async worker and server-thread return hop;
- permission gate and child lookup permissions;
- preview/mutation distinction;
- undo-stack affected-ID semantics;
- user-visible localization;
- error handling and zero-result behavior.

Pay special attention to candidate changes that affect only one command path: a radius cap added to lookup does not prove rollback/restore/purge use the same safety bound.

## Storage and release packaging

Check all declared storage backends and their factory branches. Run SQLite tests where available, but mark MySQL/PostgreSQL as unproven until a real driver/backend path is exercised.

Inspect build scripts for:

- `shadowJar` / shaded core;
- JarInJar declarations and exact versions;
- loader-specific nested-jar merge tasks;
- remapping/reobfuscation order;
- final classifier selection;
- final jar contents (`network/vonix/guardian/core/...`, `META-INF/jarjar/...`, metadata).

A compile-only gate cannot prove that a final drop-in artifact contains its runtime dependencies.

## Historical documents

For every gap inventory or parity document, record its stated target commit/version first. Then compare each claim against current source and tests. Mark stale claims as stale rather than carrying them into the current verdict. Historical docs are evidence about an earlier state, not current candidate proof.

## Report minimum

Return:

1. candidate identity and digest status;
2. before/after git state;
3. commands and exact results;
4. per-cell and per-feature evidence;
5. P0–P3 findings;
6. external blockers;
7. release verdict, explicitly not acceptance unless the requested acceptance authority is present.

Keep the final report concise and evidence-led. Prefer a matrix and a short finding list over a long narrative.
