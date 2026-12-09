# Companion-model review routing

Use this reference when a performance or compatibility issue is reproduced in a modpack but the owner names a separate companion repository.

## Scope and identity

Audit the named companion repository as the primary code target before editing an adjacent host-mod or server candidate. Keep these identities separate:

- upstream/ARR implementation;
- companion source tree and exact commit/tree;
- packaged companion JAR and SHA-256;
- deployed `/mods` inventory;
- separate compatibility/deadlock patch.

Source presence, a release JAR, or an earlier runtime log does not prove live installation. A companion may be the wrong attribution target if it is absent from the captured runtime inventory.

## Ordered multi-model repair

For owner-requested deep review followed by implementation:

1. Freeze the exact companion candidate and complete source/artifact manifest.
2. Run the requested independent read-only review first.
3. Pass the exact actionable findings—not a paraphrase—to the requested implementation lane.
4. Rerun parent-owned tests, build, artifact, scope, and hash gates.
5. Freeze a successor candidate after any material source, test, documentation, or artifact change.
6. Obtain fresh independent review against the successor. Never reuse the predecessor verdict.

A provider/CLI success, worker exit, progress output, or review prose is not completion evidence. Require durable output, exact candidate identity, changed-path read-back, and independent verification.

## Route distinctions

Keep direct transports distinct. If the requested Grok Build route is unavailable, record that provider blocker rather than silently substituting the orchestrator. An owner-authorized direct Routera Grok route is a same-contract fallback only after a fresh bounded probe proves the exact client/provider/model and usable returned identity. Report it as **direct Routera Grok**, not Grok Build CLI. Provider configuration or catalog visibility alone is not route proof.

## Performance truth

Static source review can identify CPU hot paths, allocation/retention risks, cadence defects, and missing tests. It cannot prove MSPT, RAM growth, or improvement. Keep matched before/after profiling, exact Java/runtime cell, and live deployment evidence as separate gates.
