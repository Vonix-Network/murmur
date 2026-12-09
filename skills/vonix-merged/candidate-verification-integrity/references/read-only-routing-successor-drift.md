# Read-only routing successor drift matrix

Use this reference for advisory reviews of a packet that proposes changes to active routing doctrine, profile config, `SOUL.md`, or durable memory.

## Evidence channels

Keep these channels separate:

- **Packet claim:** declared files, baseline hashes, proposed paths, route proof, and exclusions.
- **Proposed candidate:** an in-memory config/text transformation; never write it during review.
- **Live read-back:** current hashes, parsed structure, stale-phrase counts, and out-of-band drift.

A packet can be semantically correct while the live state is no longer the packet it describes.

## Replayable sequence

1. Extract the packet's declared paths and hashes. Hash each live file before any route probe or other work.
2. If an immutable baseline backup exists, verify that its hash equals the packet hash; use it only as a comparison anchor, never as permission to overwrite live state.
3. Parse YAML with a loader that rejects duplicate mapping keys. Report only root/path types and semantic changed paths. Construct the proposed scalar change in memory and diff it against the packet baseline.
4. For prompt/doctrine text, apply replacements in memory. Record exact stale-phrase counts before/after, changed-line count, preservation of required safety markers, and memory append line count/length. Scan only the proposed delta for secret-, token-, and URL-like patterns; do not print matched values or baseline lines.
5. Run the exact route proof as a bounded read-only probe. Capture only exit status and non-sensitive identity markers such as the expected model/default/authenticated-route indicators.
6. Re-hash every declared live file and compare the final path/hash set with the initial and packet sets. Also compute the semantic baseline-to-live path diff; a changed authorization/MCP scope leaf is a real out-of-scope drift even when the proposed config leaf is correct.

## Disposition rules

- `PASS` is allowed only when the final live files still match the packet baseline, the proposed delta path set is exact, duplicate keys are absent, route proof is fresh, and all safety/effect boundaries are preserved.
- Any mid-review hash/size/line-count drift is `BLOCKED`/`FAIL` for the packet. Do not attribute it to the verifier without evidence.
- Any live path outside the proposed delta is a scope mismatch. Do not waive unrelated config, authorization, MCP, tool, skill, gateway, service, or memory changes.
- A pre-mutation packet should not be rejected merely because its proposed text is not yet live. It should be rejected when the packet baseline is stale or when the live state is partially/unexpectedly changed.
- Issue a successor packet with fresh hashes, explicit supersession, and fresh independent verification after reconciliation. Acceptance and effect authority remain separate.

## Provenance-scoped removal closure

For cleanup requests narrowed to `manually added`, `only what was requested`, or an equivalent provenance predicate, packet-local assertions are not provenance evidence. Freeze the exact historical comparison input inside the successor packet (or a bounded sanitized excerpt plus a separately hashed source manifest) and bind it to the exact target path. Record, without raw values:

- the target path and semantic removal category;
- historical-source identity and hash;
- whether the exact fragment is absent from the historical source, present exactly once in the fresh baseline, and absent from the proposed candidate;
- the fragment hash/byte count and the operation-to-evidence mapping;
- preserved invariants, especially approved-route/data-class, authentication/provider binding, owner/effect, and verification rules.

After generating the packet, re-read the provenance manifest and assert that its target path, copied historical path, operation path, and fragment hash all agree. Do not rely on a variable or directory name that was used earlier in generation. Hash the provenance files themselves before freezing. A packet whose evidence is attached to the wrong path, stale baseline, or unverified source is invalid and must not be sent for review.

Use deletion-only edits where possible. Do not replace removed safety prose with new diagnostic, routing, or authority semantics in the same candidate; such rewrites expand scope and make a clean-looking diff overbroad. Preserve general ownership/data-class boundaries and protected authentication/binding procedures unless the owner explicitly requested those exact rules and their provenance is proven. If the candidate is overbroad, issue a successor pin rather than repairing the frozen packet in place.

## Exact-Sol rejection and successor handling

A complete exact-Sol `BLOCKED` or `OVERBROAD` result is a current-candidate gate failure, not a transport success and not permission to apply a parent-green candidate. Preserve the exact verdict and findings, stop approval/application, narrow or repair only the reproduced findings, and issue a fresh successor pin. Re-run parent gates, recompute every source/diff/provenance hash, and dispatch fresh exact Sol against the successor only. Do not reuse a predecessor verdict, overlap reviews for superseded pins, or let an unreviewed/invalid intermediate packet become the supersession base without recording its invalid status.

Before every successor freeze, re-read and hash the complete proposed path set from live state. If any unrelated path drifted after the predecessor pin, preserve the fresh live content, record the path/hash delta as out-of-band or unknown-attribution, and build the successor from that fresh state. Never revert or absorb the drift merely to restore an old hash. Verify that unchanged paths remain byte-identical to the fresh baseline and that the final candidate tree contains no unmanifested files.

## Safe reporting shape

Report: verdict; initial/final hash match status; YAML types and changed paths only; proposed-vs-live distinction; stale phrase/marker results; provenance target/hash binding; route-proof and exact verifier identity; out-of-scope drift; successor relationship; and withheld effects. Never include config scalar values, environment values, provider URLs, credential-bearing lines, or full prompt/memory text.
