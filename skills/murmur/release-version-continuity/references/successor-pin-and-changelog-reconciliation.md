# Successor pin and changelog reconciliation

This reference condenses the reusable r59-derived release-continuity procedure. It is evidence guidance, not publication authority.

## Freeze-time checklist

1. Read repository instructions and current Git state. Record source root, branch, HEAD, tree, default branch, dirty entries, release version, and supported cells/artifacts.
2. Read local tags and remote release/tag metadata. Preserve the latest immutable release; do not infer the current published version from local source or an unpushed commit.
3. Parse `CHANGELOG.md` headings. Require `[Unreleased]` first, valid SemVer labels, descending release dates, explicit prerelease entries, and coverage for every published version. Keep a dated release section's content intact when adding historical repairs.
4. Inventory every version surface: build properties, embedded metadata, filenames, README/docs, release notes, tags, and release title. Derive primary artifact count from the current matrix, excluding source/derivative outputs unless explicitly requested.
5. Make all documentation/version/source changes first. Commit the final tree. Then generate source/artifact manifests, raw-byte SHA-256 hashes, and a canonical pin digest from JSON with top-level `pin_digest` omitted, sorted object keys, compact separators, UTF-8, and list order preserved.
6. Run fresh parent gates against the exact pin. Record command, exit result, structured test totals, matrix summary, archive validation, metadata, and dirty-tree exclusions.
7. Dispatch one independent read-only verifier with the exact pin, commit/tree, manifest hashes, artifact paths/hashes, and a predeclared ordered check plan. Require structured output, `mutations_made: false`, findings, blockers, unavailable evidence, and `effects: NOT_PERFORMED`.
8. If any changelog/docs/version/source/support-file/scope change occurs after a manifest, hash, runtime, or verdict was produced, stop using that evidence. Issue a successor, rebuild affected artifacts, regenerate evidence, and obtain a fresh verifier result.
9. Record Hermes acceptance separately from owner effect authority. Update durable handoff/ledger with `LATEST_DEVELOPMENT` and `LATEST_PUBLISHED_DEPLOYED` as separate values.

## Acceptance read-back

Confirm all of the following programmatically before declaring the candidate accepted:

- canonical pin digest recomputes exactly;
- HEAD/tree match the pin and only explicitly permitted dirty entries remain;
- source manifest path/blob count matches the exact commit;
- artifact manifest count equals the supported primary-cell count;
- every artifact exists, has expected size/hash, valid ZIP structure, exact embedded ID/version/loader metadata, and no forbidden packaged files;
- every required core/matrix gate is fresh and successful;
- verifier identity, route, sandbox, candidate, manifest hashes, and verdict match the pin;
- blockers/findings are empty or explicitly classified;
- effects remain `NOT_PERFORMED`.

## Publication boundary

Immediately before a separately authorized effect, reread repository identity, default branch, remote target ref, existing tag/release, local HEAD, and artifact paths. Push/tag/release/upload only the pinned candidate. Afterward read back remote ref, tag target, release metadata, asset count, sizes, server-reported digests, and downloaded bytes. A successful CLI/API call is not enough.

## Failure boundaries

- Missing historical changelog coverage is a candidate defect requiring repair, not a cosmetic postscript.
- A changed documentation commit makes old artifact hashes and verifier output stale even when production code is unchanged.
- A local accepted candidate is not the latest published version until the remote ref/release and assets are independently read back.
- Missing runtime/database/client evidence must remain explicit; do not convert static acceptance into runtime readiness.
- Credentials and protected payloads never enter pins, manifests, verifier briefs, logs, or continuity records.
