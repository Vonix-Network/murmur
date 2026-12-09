# Freshness and Mirror Gates

Use this reference when a candidate has multiple reviews, generated copies, or global/profile mirrors.

## Minimum check record

- report timestamp and inspected roots
- candidate/base identifiers or digests
- complete path inventory and reference count
- current path inventory and reference count
- mirror/source/generated relationships
- runtime/config state relevant to the claim

## Decision rules

- Exact path set + exact candidate identity: `current`
- Older report, missing/extra files, or different candidate: `stale`
- Different root, capability boundary, or runtime state: `scope_mismatch`
- Identity cannot be reconstructed: `unverifiable`

Only `current` evidence can support a pass/fail decision on the current candidate. Stale evidence requires a fresh read-only verification; do not “repair” based only on the stale report.

## Mirror verification

For every acceptance-relevant relative path, compare content hashes across the canonical and mirror roots. If any mismatch exists, patch the canonical owner, synchronize the mirror, then hash/read back both trees. Do not report synchronized state from one tree's read-back alone.

## Inventory verification

Compare declared/indexed paths with the actual file set in both roots. Check missing declarations, unindexed files, duplicate source-of-truth files, required metadata headers, and source/version timestamps. A reference count by itself is insufficient.

## Capability conflict

Treat profile configuration, historical maps, and skill prose as routing hints. Resolve the live signed/runtime manifest and registered tools separately. When claims disagree, select the narrower effective capability and report the conflict as a blocker until reconciled.
