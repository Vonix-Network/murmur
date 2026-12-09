# SDK-backed provider candidate gates

Use this reference when a support bot or lightweight agent is being migrated from a large orchestration runtime to a direct Python SDK, especially when the SDK/API surface is new, preview-grade, or only partially documented.

## Evidence vocabulary

Keep these claims separate in the candidate ledger:

- `PACKAGE_INSTALL`: the package installs in a disposable environment.
- `PUBLIC_API_IMPORT`: the intended classes/enums/signatures import and inspect successfully.
- `OFFLINE_PROVIDER_PATH`: the candidate provider calls the SDK through fake objects and returns deterministic text without credentials or network access.
- `AUTHENTICATED_LIVE_CALL`: a separately authorized model request succeeds with the intended auth route.
- `APPLICATION_PATH`: the real bot/Discord request path reaches the provider and preserves response, grounding, and safety contracts.

`PACKAGE_INSTALL`, `PUBLIC_API_IMPORT`, and `OFFLINE_PROVIDER_PATH` do not imply `AUTHENTICATED_LIVE_CALL` or `APPLICATION_PATH`.

## Reusable procedure

1. Pin the candidate source and keep evidence/logs outside the submission tree.
2. Create a disposable virtual environment under `/tmp` or another approved non-production location.
3. Remove credential variables from the probe process environment. Never print credential values or inspect auth files.
4. Install only the exact SDK version needed for compatibility evidence.
5. Inspect the public constructor, async/sync methods, response type, response extraction method, tool enums, and config surface with Python introspection. Do not infer APIs from a worker's prose.
6. Build the candidate's config with zero workspaces and the minimum allow-listed tools. Confirm that read-only retrieval tools and the terminal/finalization mechanism are distinct.
7. Exercise the candidate provider itself with fake SDK classes or monkeypatches. Verify that it constructs the SDK client, enters/exits any async context manager, awaits the model call, extracts the response, and maps errors to the application's provider contract.
8. If the application-facing method is synchronous but the SDK call is async, test both a normal synchronous caller and a caller already inside an active event loop. Do not leave a raw `asyncio.run()` bridge that fails under nested event-loop callers.
9. Run compile, unit, smoke, packaging, forbidden-path, and secret-value gates independently of worker self-report.
10. Record live authentication, quota, Discord gateway, production-path, and user-path checks as unavailable until separately and safely exercised.

## Example API-fact pattern

For the Antigravity SDK compatibility probe used by VeltSupport, the verified public surface was:

- `Agent(config)` constructor;
- `LocalAgentConfig(...)` with explicit `tools`, `workspaces`, `model`, `api_key`, `vertex`, `project`, and `location` fields;
- `CapabilitiesConfig(...)` with an explicit `enabled_tools`/`disabled_tools` policy;
- `Agent.chat(prompt)` as an async method returning `ChatResponse`;
- `ChatResponse.text()` as the synchronous text extraction method;
- async context-manager methods on `Agent`;
- `BuiltinTools.FINISH` as the bounded completion tool.

These facts proved compatibility of the installed package, not entitlement to a live model. The provider was not considered complete until its own `complete()` method was tested against fake SDK objects rather than merely constructing a configuration or unconditionally raising an offline adapter error.

## Common false positives

- A worker writes an adapter and a config factory but never invokes the SDK.
- A package import passes while the application calls the wrong sync/async method.
- A fixed-marker CLI probe proves launcher reachability but not model entitlement, quota, or useful output.
- An offline fake model proves the application contract but not Gemini/Antigravity auth, rate limits, safety behavior, or Discord connectivity.
- A passing smoke command exercises a fake provider while the configured live provider remains unreachable.

## Required reporting

State the exact candidate identity, SDK package/version, API facts exercised, offline provider result, live-auth result, application-path result, unavailable gates, and `effects: NOT_PERFORMED` unless a separately authorized effect was independently read back. Never label an offline-only candidate production-ready.
