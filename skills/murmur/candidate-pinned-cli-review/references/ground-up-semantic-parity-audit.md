# Ground-up semantic parity audit

Use this reference when an owner asks for a coding-CLI auditor to inspect a project from the ground up and compare it with an upstream/reference implementation, especially when the request includes “every feature,” compatibility, or parity.

## Scope and authority

- Treat the work as R3 correctness/security review unless it is clearly narrower.
- Freeze one exact candidate before dispatch: repository, branch, commit, tree, allowlisted source paths, manifest digest, and audit-pin digest.
- Pin both the stable reference release and the current upstream tip. A stable tag is not the latest feature baseline.
- Use the external auditor as advisory only. It may recommend repairs, but it cannot edit the candidate, accept the candidate, publish, deploy, migrate, restart, or grant effect authority.
- Keep the audit checkout read-only and separate from production, live server trees, databases, worlds, credentials, and artifact publication paths.

## Packet construction

1. Read the project registry/manager continuity and the repository identity first.
2. Fetch or open the official reference source read-only. Record exact tag/commit and current-tip commit/date/subject.
3. Create a bounded brief with:
   - exact candidate identity;
   - exact reference identities;
   - source-only and test-reading requirements;
   - explicit no-build/no-runtime or explicit runtime scope;
   - a required structured JSON schema;
   - a complete feature-row contract.
4. Define digest semantics in the packet. For a self-referential JSON manifest, state the canonical encoding precisely, remove only the digest field, and record the raw-file SHA-256 separately. Never make the auditor infer whether a digest is raw or canonical.
5. Preflight every absolute path and hash. Reject stale paths, ellipsis markers, mismatched candidate IDs, and referenced evidence that no longer hashes to the recorded value.
6. Run a fixed-marker route probe with the exact model/provider/sandbox/reasoning settings used for the substantive audit.

## What the audit must trace

For every feature family, trace the complete path rather than matching names:

`producer/listener -> event normalization -> queue/outbox -> storage/schema -> query/parser/API -> command/UI -> rollback/restore/mutation -> user-visible result`

Select the domain checklist that matches the product; do not force Minecraft-specific criteria onto unrelated agent or web applications.

### Agent-runtime and multi-surface products

1. Recover ambiguous reference identities from the owner's actual earlier links before researching; do not silently replace a named project with a better-known one from the same vendor. Pin public stable releases and current tips independently. For proprietary products, use official behavior documentation and release notes; a public support repository is not their full application source.
2. Trace each capability through `user intent -> model-visible schema -> dispatcher -> real executor -> scoped state -> returned result -> visible UI`. Check native memory/recall/skills, delegation and steering, background processes, MCP discovery/calls, browser interaction and vision. A settings/API endpoint without a model-facing consumer is not native agent tool parity; a generic shell escape is not equivalent native semantics.
3. Compare advertised tools, effect-classification tables, execution guards and UI enabled/disabled reasons. Preserve fail-closed unknown handling; repair missing explicit classification rather than allowing unknown effects. A projected disabled flag proves the display state, not necessarily executor refusal—test both.
4. Distinguish fleet bookkeeping from agent execution. Exercise an explicit mission and verify an independent turn/process actually starts, produces output, reaches completion/failure and is cancelled by its owner. A `running` enum, claimed task, lease or shared-board record is insufficient.
5. Inventory all shipped CLI/native/UI entrypoints and supported launch paths before filing product-wide absence. Trace alternative binaries and older shells separately. A window-realization test does not prove chat submission, streaming, sessions, settings or approvals; require those workflows against an isolated server.
6. Separate standalone optimization/benchmark commands from normal-agent integration. Check that context compaction, prompt-cache metadata, lazy skill/tool loading, bounded queues, improvement lessons and adopted harnesses actually affect the intended workflow. Do not report a deterministic demo as model-quality evidence or vendor benchmark scale as product capacity.
7. Reconcile completed feature branches against the exact integration ancestry. If browser, SDK, memory or UI work remains on separate commits, mark combined coverage unverified and assemble a reversible successor with hunk-level semantic reconciliation, combined gates and a fresh review; never count branch completion as shipped functionality.
8. Keep performance claims in a separate matched-measurement ledger: same model/provider, workload, context, concurrency, build and warm/cold-cache conditions. Record actual latency, resident memory and reported token/cache usage; do not claim optimization gains from source size, configuration or an isolated health request.

### Minecraft audit/plugin products

At minimum inspect:

- build profiles, version synchronization, resource/mixin/entrypoint declarations, packaging and dependency inclusion;
- storage engines, migrations, transaction/savepoint boundaries, retry/idempotency, quarantine/outbox, purge and backup semantics;
- queue bounds, backpressure, cancellation, ordering, concurrency, and failure compensation;
- every logging producer and action type, including chat, commands, sessions, entities, hanging entities, containers, inventory, fluids, explosions, pistons, signs, world events, and modded attribution;
- query grammar, aliases, filters, permissions, pagination, radius/world/editor integration, preview/count/verbose/silent/optimize behavior;
- rollback/restore/undo selection, old/new state fidelity, NBT/items/inventories/entities, paired actions, previews, cancellation, partial failure, compensation, and repair-required state;
- command registration, aliases, child permissions, player/console restrictions, reload/status/consumer/migration/teleport/give operations;
- public API signatures, typed results, null/disabled semantics, mutation methods, events, metadata, and compatibility facades;
- configuration fields, per-world overrides, logging toggles, auto-purge, privacy, language, debug/network behavior, and all supported backends;
- every loader/version cell independently. Never generalize one loader’s event or mixin behavior to another.

## Feature matrix rules

Each row must include:

- feature and category;
- stable-reference status plus exact source/doc paths;
- current-upstream status plus exact source/doc paths;
- candidate status: `FULL`, `PARTIAL`, `MISSING`, `INCOMPATIBLE`, or `UNVERIFIED`;
- exact candidate file:line evidence;
- tests/runtime evidence and whether it actually ran;
- loader/version coverage;
- compatibility or architectural explanation;
- repair priority.

`FULL` requires the producer/consumer path, registration, semantics, and test or equivalent source evidence. Matching command names, class names, or docs is not enough. If a behavior depends on a packaged server, client, world, database, external integration, or live event delivery that was not run, mark it `UNVERIFIED` even when static code looks correct.

Do not claim complete parity unless every required row is covered and full under the declared baseline. If the project intentionally diverges, record an explicit compatibility decision and remove or qualify any public claim of drop-in parity.

## Parent-side reconciliation

After completion, Hermes must independently validate:

- process exit and durable structured output;
- schema and required keys;
- exact candidate ID/commit/tree and unchanged candidate checkout;
- no mutations, generated files, secret contamination, or external effects;
- stable/current reference identities;
- matrix population and status counts;
- unavailable runtime/build evidence;
- actual CLI transcript header: CLI version, model, provider, sandbox, and workspace.

The transcript header is authoritative for route execution. Do not blindly trust a model-generated `route` field. If the JSON route field disagrees with the transcript, preserve the report unchanged, classify the field as a reporting defect, and record the actual route in a parent-owned readback. Do not silently edit the auditor’s artifact.

Structural loader registration, existing XML reports, source presence, successful process exit, or service-active state are not runtime proof. Distinguish:

- `PASS`: the named deterministic check actually ran and passed;
- `UNVERIFIED`: the check was not run or depends on unavailable runtime/integration evidence;
- `BLOCKED`: the exact evidence or route contract is invalid.

## Packet defects and successor handling

If the packet, pin, brief, or referenced digest is wrong, stop interpretation. Preserve the original run as superseded provenance, repair the packet rather than the candidate, issue a unique successor pin/brief/output path, recompute every digest, and obtain a fresh independent run. Never repair the old pin or reinterpret a verdict produced from a malformed packet.

If the auditor times out without complete JSON, preserve the transcript, inspect it for a recoverable exact-identity object, and classify missing/partial output as `BLOCKED`; do not substitute a worker report or a Hermes self-review. A successful tiny route probe proves only route capability, not substantive review completion.

## Reusable evidence pattern

Report structural registration coverage and semantic/runtime coverage separately. A complete loader-registration sweep or populated tool registry can coexist with partial, missing or unverified behavior rows. Count each status mechanically from the matrix and keep unavailable activation checks visible; never round structural coverage up to feature parity.

## Final reporting

Report concise owner-facing results with:

- candidate and reference pins;
- auditor route as proven by transcript;
- finding counts and exact P1/P2 evidence;
- parity counts and the most important missing/partial rows;
- unavailable checks and why they matter;
- mutations/effects (normally none);
- acceptance status (normally not granted by the audit itself);
- separately authorized next actions.
