# Parallel-wave reconciliation

Use after a delegated fan-out or multi-workstream completion wave.

## Lane ledger

Maintain one row per lane:

| Lane | Candidate pin/hash | Result path | Result schema | Process terminal? | Artifact read-back | Parent gates | Independent verdict | Effects | Disposition |
|---|---|---|---|---|---|---|---|---|---|
| `<name>` | exact identity | unique absolute path | valid/non-empty | yes/no | hash/size/read-back | pass/block/fail | accept/reject/escalate/pending | none/list | terminal state |

## Closeout sequence

1. Freeze the lane roster before dispatch. Assign a unique result path and required JSON schema to each worker; do not reuse a shared report path.
2. Wait for a terminal state. A live process, dispatch return, output preview, or `notify_on_complete` registration is not a result.
3. Read the exact result path. Treat missing, zero-byte, malformed, stale, or candidate-mismatched output as a failed evidence gate.
4. Verify each lane's claims against the current filesystem and process state. Recompute hashes and sizes for every primary artifact. Read referenced logs and confirm their candidate identity.
5. Cross-check shared, load-bearing claims across lanes and against parent-owned evidence: target versions, dependency membership, counts, gate status, timestamps, and hashes. Parallel reports can have different source cutoffs; a later completion is not automatically fresher. Resolve conflicts from exact artifacts and primary sources or retain a blocker—never average counts or choose by majority. Validate artifact semantics as well as schema/hash: recompute counts from raw rows and check that categories, flags, and documented totals agree.
6. Reconcile source changes and dirty-tree paths. Any post-report source/artifact change requires a successor pin and fresh parent gates.
7. Separate candidate completion from acceptance and from effects. A lane may be `candidate_complete` while independent review is pending; a verified candidate may still require owner-authorized deployment, restart, publication, billing, DNS, or messaging.
8. Close the wave only when every lane has a durable terminal disposition. If a lane is missing or malformed, keep it blocked/escalated and say exactly which result is absent.
9. Report only the narrow verified facts: disposition, identity/evidence match, gates, independent verdict, changed paths, defects, residuals, unavailable runtime evidence, and effect authority.

## Exact modpack scope inventory

When a request depends on the contents of a named modpack release, pin the exact pack project/file ID, version, game version, loader, and archive hash before counting dependencies. Parse the manifest and modlist, reconcile their rows one-to-one, and preserve project/file IDs; classify species content separately from utilities, variant loaders, cosmetics, maps, and compatibility fixes. Verify included add-ons against their own primary pages/files. Promotional species/variant totals and a union of related add-on pages are not an exhaustive roster; leave unnamed, overlapping, or unpinned content unresolved. If metadata answers the question, read only manifest/modlist metadata and do not extract mod JARs or override assets.

## Negative cases

- All workers claim success but required result files are absent: wave is blocked.
- One lane passes build/runtime while another is rejected: do not summarize the wave as complete.
- A report says “deployed” but no independently read-back live artifact/effect exists: downgrade to candidate-only or blocked.
- A process exits cleanly without a structured verdict: no verdict.
- A report path contains a prior or different candidate identity: stale evidence; issue a successor pin.
- A result file is written after the worker process is killed or timed out: inspect it, but do not treat late output as a valid terminal result without reconciling process and candidate identity.
