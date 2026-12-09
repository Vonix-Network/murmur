# Release-successor evidence reconciliation

Use this reference when an accepted candidate must become a distinct release-ready artifact, especially when the repository already has immutable tags/releases or when inherited README claims exceed the current incident evidence.

## 1. Separate functional acceptance from release readiness

A verifier may accept a candidate for a bounded behavior while release continuity remains blocked. Keep these records separate:

- functional candidate pin and independent verdict;
- post-acceptance release-successor pin;
- final artifact/build/runtime evidence;
- Hermes acceptance for the exact successor;
- owner-authorized publication effect.

Do not reuse an older candidate's JAR hash, runtime log, or verifier verdict after changing version metadata, changelog, README, packaging metadata, or the artifact.

## 2. Rebuild identity is authoritative

After the final source and documentation commit, run the pinned Java/toolchain build. Hash the resulting JAR after that build, even when the filename and byte count are unchanged. Archive regeneration can change bytes without changing source behavior. If the hash changes:

1. invalidate the earlier artifact pin and artifact-bound runtime evidence;
2. issue a successor pin with the post-build size and SHA-256;
3. stage that exact JAR into the disposable runtime;
4. rerun package and runtime gates;
5. obtain a fresh independent review for the successor.

Never hand-copy a worker-reported hash into a final packet; recompute it mechanically.

## 3. Bind runtime evidence to the exact candidate

A packaged runtime wrapper should record, before launching:

- candidate pin ID and canonical pin digest;
- candidate commit;
- source/artifact path and SHA-256;
- staged runtime path and read-back SHA-256;
- exact dependency hashes and runtime versions;
- gate start/end time and the result;
- clean-stop/process evidence.

A prior log that proves mixin application or server readiness but lacks the current candidate ID is provenance only. A server reaching `Done` proves readiness and mixin activation only; it does not prove an in-world reproduction or user-path fix.

## 4. Check immutable publication state before versioning

Read the remote default branch, tags, releases, embedded versions, and asset identities before selecting a release version. If the target version or tag already exists, never overwrite or relabel it. Choose a distinct SemVer successor on the correct maintenance line and document why a parallel prerelease line remains separate. Match the successor version across:

- project metadata;
- embedded `mods.toml`/equivalent metadata;
- artifact filename;
- Git tag;
- GitHub release title and notes.

A functional candidate embedded as an already-published version is not release-ready until it is rebuilt under a distinct version.

## 5. Reconcile inherited documentation against current evidence

Before release, inspect README, changelog, and release notes for claims inherited from earlier incidents. Classify each claim as confirmed, retained historical behavior, hypothesis, or unresolved. When two nearby events have different signatures, state the separation explicitly rather than letting shared timing or a shared modpack imply one cause.

For crash investigations, a direct exception path can be confirmed while a nearby watchdog report remains unresolved if its server-thread causal stack is absent. The release must say which event the companion addresses, what evidence was actually exercised, and what it does not claim. Do not claim an in-world reproduction, quantitative performance improvement, or a watchdog fix from build success, mixin application, or a `Done` marker alone.

## 6. Changelog continuity

Use Keep-a-Changelog 1.1.0 structure with `[Unreleased]` first, standard categories, reverse chronological dated releases, preserved older history, and explicit historical summaries for remote tags missing from the local file. Keep a new maintenance-line section distinct from older prerelease lines. Update comparison links only after the final target version is chosen.

## 7. Final gate order

```text
final source/docs commit
→ source manifest and clean-tree check
→ Java 17 clean check build
→ exact JAR hash/metadata/package audit
→ exact-artifact disposable runtime gate
→ fresh candidate-bound independent review
→ Hermes acceptance
→ separate owner publication authority
```

Any source, version, docs, dependency, package, or artifact change after independent review creates a successor and invalidates the prior release evidence. Publication, deployment, restart, downstream upload, and live installation remain separate effects.

## Pitfalls

- Same filename and byte count do not establish same artifact identity.
- A worker hash is not final after Oro rebuilds the JAR.
- A runtime log with no candidate marker cannot prove it exercised the current pin.
- Existing GitHub tags/releases are immutable; do not reuse a version because the new artifact is “only a small fix.”
- A README’s historical deadlock narrative may be valid background but still overclaim the current watchdog incident; reconcile it to the current evidence ledger.
- A blocked destructive cleanup in a disposable runtime is not permission to bypass the safety gate; prefer a fresh bounded runtime or obtain explicit owner authorization for generated-test-data cleanup.
