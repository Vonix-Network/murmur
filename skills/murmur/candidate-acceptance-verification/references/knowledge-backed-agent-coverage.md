# Knowledge-backed agent coverage

Use this reference for public Minecraft/support agents whose answers depend on a wiki, SQL corpus, MCP tools, or local research files.

## Coverage ledger

Track each live server/pack and priority mod with these fields:

```text
subject | exact server/pack binding | source artifact/version | source URLs | freshness | coverage areas | status | retrieval tool | probe question | evidence path
```

Allowed status values:

- `covered` — source-bound content exists, is fresh enough for the task, and a retrieval probe returned it.
- `needs-research` — inventory or thin extraction exists, but practical gameplay guidance is incomplete.
- `missing-source` — the pack/mod identity or authoritative source artifact is unavailable.
- `stale` — content exists but its source/data timestamp is older than the current pack or freshness policy.

Never collapse `needs-research`, `missing-source`, or `stale` into `covered` because a search result or article count is nonzero.

## Pack acceptance matrix

For every current server/pack, verify:

1. exact name, Minecraft version, loader, release, and server binding;
2. exact installed mod inventory from the pack/server artifact;
3. pack overview and expected gameplay loop;
4. progression and first-session guidance;
5. important dimensions, structures, bosses, biomes, and worldgen;
6. item/block/entity lookup coverage;
7. recipe and prerequisite coverage;
8. common troubleshooting and compatibility notes;
9. source URLs, source kind, source version, and update timestamp;
10. a representative retrieval probe that answers a player question without inventing missing facts.

A pack with zero server-bound wiki rows is a hard coverage gap even if global item/recipe tables contain rows for a similarly named or older pack.

## Per-mod depth tiers

- **Tier 0 — installed identity:** mod ID, jar/version, loader, pack binding, public inventory facts.
- **Tier 1 — player-critical:** JEI/REI/EMI, storage, transport, travel/maps, questing, food, combat/progression, and server-specific utility mods. Require practical how-to workflows and troubleshooting.
- **Tier 2 — gameplay mods:** every distinct gameplay mod in each active pack. Require purpose, prerequisites, key content, progression, integration, and common failure modes.
- **Tier 3 — external popular reference:** widely used mods not installed on Vonix. Label `reference-only`; do not imply server availability or compatibility.

Jar extraction can close Tier 0 and seed Tier 1/2, but cannot close deep research by itself.

## Runtime parity matrix

Compare these sets explicitly:

```text
model-advertised tools
public trust-gate allowlist
backend registry
per-tool database flags
live process registration
```

Then run, in order:

1. syntax and deterministic unit/contract tests;
2. read-only database schema and row/freshness checks;
3. authenticated tool calls for wiki search/get and representative research handlers;
4. response-envelope, tenant/status filtering, bounded-output, and source-attribution checks;
5. service-boundary activation/read-back;
6. fresh Discord/user-path probes.

Health, process-active, configuration presence, an unauthenticated `invalid_signature`, or a source-level registry count does not prove live tool activation.

## Evidence rules

- Keep candidate construction, independent verification, acceptance, restart/deployment, and publication separate.
- Do not read credentials to prove HMAC or provider readiness; use approved secret-safe callers or structural metadata.
- Preserve unrelated dirty-tree changes and pin the exact candidate path set before verification.
- If the execution host prevents a service-boundary action, report runtime activation as unavailable rather than substituting SQL/source evidence.
- A fresh failed or partial probe is evidence of a gap; do not retry blindly without inspecting current state and candidate identity.
