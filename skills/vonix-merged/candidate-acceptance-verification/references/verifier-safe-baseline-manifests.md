# Verifier-safe baseline manifests

Use this reference when accepting an R3/R4 candidate in a dirty repository with protected or sandbox-inaccessible files.

## Procedure

1. Freeze the candidate pin before verification. Hash the canonical pin with the top-level `pin_digest` omitted, sorted object keys, compact separators, UTF-8, and preserved list order.
2. Build a baseline manifest from the pre-candidate source/control inventory. Hash files, but do not read or persist protected payloads.
3. Exclude files whose contents are protected or whose path cannot be reached by the independent verifier. A practical metadata-only rule is to exclude regular files with mode `0600` and files below directories with mode `0700`. Record the rule and count, not file contents.
4. Record the manifest SHA-256 in the successor pin. Include `expected_changed_paths`, `missing`, and `unexpected_diffs` fields in the parent-gate packet.
5. Before dispatch, independently reconcile every readable manifest entry and confirm that the changed-path set is exactly the pinned set. Protected exclusions are scope boundaries, not proof of unchanged content.
6. If a manifest digest, pin digest, or candidate hash is wrong, issue a successor pin. Never repair a pin in place.
7. If a read-only verifier cannot write its own verdict artifact, capture stdout with the launcher output option. Do not make verifier self-creation of a report a required acceptance gate.
8. Require the verifier to report `mutations_made:false`, rerun deterministic gates, and recheck candidate hashes after testing.

## Suggested manifest metadata

```json
{
  "scope": "source and control files reachable by the verifier",
  "exclusion_rule": [
    "mode-0600 regular files",
    "files below mode-0700 directories"
  ],
  "excluded_count": 0,
  "files": [],
  "expected_changed_paths": [],
  "missing": 0,
  "unexpected_diffs": 0
}
```

## Failure handling

- EACCES on protected baseline entries is an evidence-scope problem, not a candidate defect. Refine the manifest by policy and issue a successor pin.
- Do not silently change the baseline, verifier scope, or candidate paths after dispatch.
- Do not include credentials, applicant payloads, raw logs, or protected file contents in the manifest, pin, worker brief, or verdict.
