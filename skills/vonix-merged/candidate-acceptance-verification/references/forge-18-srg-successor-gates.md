# Forge 1.18.x SRG successor gates

Use this reference for Forge 1.18.x Mixin candidates whose development namespace and packaged production namespace can select different methods or injection targets.

## 1. Preserve the source lineage

- Continue from the exact accepted/frozen source tree when the owner asks for a successor. Do not create a parallel implementation tree or silently replace the baseline with a newly extracted archive.
- Keep source-candidate identity separate from disposable runtime identity. A cleaned disposable runtime is not proof that the source tree was replaced.
- If the prior disposable tree was deleted, use one new disposable extraction only, record the fallback honestly, and never rename it as the predecessor runtime.
- After every source, test, documentation, metadata, or artifact edit, issue a successor pin. A prior artifact hash or review does not transfer.

## 2. Exercise the feature family that failed

A default or host-dependent config can leave the failing Mixin family unvisited. For a worldgen or scheduler repair:

1. Read the generated config schema and the effective runtime config.
2. Set the affected feature explicitly on in the disposable candidate, for example `threadedWorldGen.enabled = true`.
3. Record that setting in the runtime evidence.
4. Require both the exact Mixin-applied marker and a readiness marker such as `Done (`.
5. Scan the complete log for `MixinApplyError`, `InvalidInjection`, `InvalidInjectionException`, linkage failures, fatal markers, and crash reports. `Done (` alone is insufficient.

A prior default-disabled boot is limited evidence; it does not close the enabled feature gate.

## 3. Diagnose official versus SRG targets

For every cross-namespace `@Inject` or `@Redirect`:

- Inspect the exact production/SRG class with `javap` or equivalent bytecode tooling.
- Verify the owner, method name, descriptor, and invocation count in the actual target method.
- Inspect generated refmap/class strings in the built JAR.
- Keep official-mapped development evidence separate from packaged SRG runtime evidence.
- Preserve the prior candidate when the runtime disproves a source-string assumption.

When a grouped `@Inject` at an exception-producing invocation fails its required callback group in the packaged Forge runtime even though the bytecode invocation exists, prefer a narrow direct `@Redirect` that preserves the original call result and performs cleanup before returning it. Keep normal-return cleanup separate. Add a source/bytecode contract test for the exact target selector and a packaged runtime gate for the actual failure path.

## 4. Candidate and runtime evidence

Bind one tuple everywhere:

- source root and changed paths;
- primary JAR path, filename, byte count, and SHA-256;
- runtime-copy path and matching SHA-256;
- config feature state;
- Forge/Minecraft/Java identity;
- runtime log path and digest;
- pin digest.

Recompute the tuple after the final build and before independent review. Clean only disposable runtime trees after preserving durable logs and reports. Production effects remain separate and are never implied by candidate acceptance.

## 5. Terra review and artifact delivery

If the owner requires Terra before delivery, use only the exact contracted Terra route and reasoning level from the governing acceptance skill. A Luna review, model name in a prompt, catalog entry, process exit, empty transcript, timeout, or transport success is not a Terra verdict.

Require a complete durable verdict that names the exact candidate pin, artifact hash, findings, evidence, boundary, and effects. If Terra stalls or returns no verdict, classify verification as `BLOCKED` and do not attach/send the artifact. Do not verifier-shop or downgrade the route. Preserve the candidate and report the exact blocker; retry only after inspecting the route/process state and without changing the candidate silently.

## Reporting

Use:

```text
Status: CANDIDATE | ACCEPTED | BLOCKED
Source lineage: <reused exact tree or explicit fallback>
Feature gate: <effective setting and runtime marker>
Artifact: <path, bytes, SHA-256>
Runtime: <Forge/Minecraft/Java, log, readiness, fatal scan>
Review: <exact route/model/reasoning and durable verdict or BLOCKED>
Effects: <NOT_PERFORMED or exact owner-authorized effect>
```
