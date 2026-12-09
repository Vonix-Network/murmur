# Provider-candidate and live-coverage gates

Use this reference when a VeltSupport/Nyx provider candidate (AGY, another SDK, or a local model adapter) is being compared with the live Hermes/MCP deployment.

## Core distinction

A provider candidate and a public support service are different acceptance surfaces:

- **Candidate surface:** source tree, pinned commit, package metadata, fake/offline SDK path, unit tests, static boundary review, and candidate artifact.
- **Live service surface:** Hermes home, configured provider, service working directory, process identity/start time, Discord gateway, MCP registry/flags, backend dependencies, approved knowledge, and bounded user-path probes.

A passing candidate test, SDK CLI presence, healthy service, HTTP 200, populated local wiki, or database row count proves only that individual property. None proves provider activation, Discord delivery, or server-scoped support coverage.

## Provider-candidate reconciliation

1. Pin the candidate source root, commit, manifest/pin digests, exact artifact paths, and effects (`NOT_PERFORMED` until separately authorized).
2. Read live service `WorkingDirectory`, `MainPID`, active-enter/start timestamp, Hermes home, and parsed provider configuration without printing credentials.
3. Search the live runtime root for the candidate package/provider. If the candidate is absent from the runtime root, it is not active regardless of source presence elsewhere.
4. Distinguish an SDK/CLI installation from a usable SDK import and authenticated model execution. Check package/import status and the provider construction path; keep authentication local and secret-free in reports.
5. Treat offline fake-SDK tests as static/provider-path evidence only. Keep these live gates separate: authenticated model call, Discord gateway connection, production activation, runtime wiki parity, and live user-path health.
6. After any source, generated artifact, support-file, or runtime/config change, issue a successor pin and regenerate dependent gates. Do not repair evidence in place.

## Exact server-scoped knowledge matrix

For every current `mc_servers` row, join by stable server ID and record:

- display name, exact version, loader/edition, modpack name, and source artifact identity;
- approved wiki article count by `related_mc_server_id`;
- public mod-inventory count by `mc_server_id`;
- item, recipe, and worldgen counts by exact `pack_slug`/`pack_name`;
- live MCP registry/flag state and bounded retrieval results.

Zero exact coverage is a blocker. Do not infer that a similarly named or historical pack covers the current server (for example, a version-5 pack does not prove version-6 coverage). A null or unresolved current `modpack_name` is an identity gap that must be resolved before ingestion or research is accepted.

Separate structured lookup coverage from deep research quality. Inventory rows, item/recipe rows, generated pages, and embeddings do not by themselves prove gameplay, progression, dependencies, troubleshooting, compatibility, citations, or current-pack context.

## Live retrieval gate

Run the smallest independent read-only sequence:

1. public MCP health: service status, database/dependency state, enabled master switch, and enabled-tool count;
2. valid and invalid HMAC/clock-skew/unknown-tool checks;
3. registry/allowlist/backend-flag comparison;
4. one bounded signed probe for wiki search/get, exact current-server inventory, mod search/info, item search, recipe search, and where-to-find/worldgen.

Structural parity is necessary but insufficient. If a direct database predicate returns matching rows while the signed MCP tool returns an empty structured result, classify it as a route/adapter/query mismatch, preserve the evidence, and add a regression test before claiming retrieval completeness. Do not silently treat a zero result as missing data until the exact tenant, pack, and handler predicate have been compared.

## Artifact-evidence freshness

Generated wheels, build directories, caches, and temporary output paths may be excluded from a source manifest while still being named in parent gate evidence. Before relying on an artifact gate:

- hash the retained artifact;
- compare it with the exact recorded path, size, and SHA-256;
- verify that the recorded artifact still exists or that an explicitly recorded relocation preserves the exact bytes;
- compare source commit and artifact build inputs.

A retained artifact whose hash differs from the pinned evidence is stale/unverifiable evidence, not a harmless cosmetic difference. Rebuild, create a successor pin, rerun gates, and obtain a fresh independent verifier before activation.

## Effect boundary

Provider installation, credential/auth setup, gateway connection, service restart, runtime replacement, database ingestion/reindex, Discord messaging, publication, or production cutover each require their own named owner effect authority. Hermes acceptance of a candidate never authorizes those effects.

## Minimum final report

Report separately:

- candidate identity and static-gate result;
- live service/provider identity and activation evidence;
- per-server exact coverage matrix;
- signed functional probe results and any DB-versus-handler mismatch;
- artifact/hash freshness;
- blockers, owner actions, and effects performed (`NOT_PERFORMED` when none).