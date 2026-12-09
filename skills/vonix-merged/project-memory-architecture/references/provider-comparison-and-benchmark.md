# Provider comparison and benchmark record

## Scope

This reference records the project-memory review performed against the recent Vonix/Hermes development workload. It is evidence for routing decisions, not a universal ranking of memory products. Re-run the benchmark when Hermes, the corpus, provider, or model route changes.

## Observed workload shape

The recent review covered 37 Discord sessions in the August 19–22 window. The work repeatedly crossed project and version boundaries:

- VonixGuardian optimization and CoreProtect-parity preservation;
- Isle of Berk runtime, Mixin, gameplay/state, and reference constraints;
- Venary ticket/API/Discord behavior;
- Viscord/NeoForge and Minecraft version lanes;
- Beyond Cosmos server/modpack operations;
- Hermes profiles, routing, memory, and independent verification.

The durable recall requirement is therefore project architecture, ownership, version scope, decisions, references, and evidence—not merely user preferences.

## Existing Hermes boundary

Use native Hermes memory for compact hot facts and preferences. Use project profiles and repository records for canonical architecture and continuity. Use `session_search` for conversation archaeology. Do not solve project-context gaps by enlarging the always-loaded memory block or injecting complete session history.

The strongest near-term candidate is a user-owned, project-scoped local fact provider:

```text
SQLite/FTS5
fact_search
fact_remember
fact_forget
prefetch() => ""
static prompt header only
```

The provider should be tools-only, reject secret-like content, attach provenance, and avoid auto-extraction in its first version. A project filter and version filter are mandatory before returning results.

## OpenViking benchmark

A prior isolated benchmark used five representative recall tasks: FTBAE workflow, live-player safety, Astro deployment, Discord embed routing, and a Cobble-J caveat.

| Profile | Quality | Total input | Warm average input | API calls | Tool calls |
|---|---:|---:|---:|---:|---:|
| Native Hermes | 24/26 | 19,028 | 117 | 5 | 0 |
| OpenViking | 26/26 | 36,433 | 3,297 | 6 | 1 |

Interpretation:

- OpenViking improved recall by 2 points on that corpus.
- Its automatic retrieval injection increased warm-turn input by roughly an order of magnitude.
- It failed the default Hermes token-efficiency goal despite better recall.
- It remains a candidate for large document/codebase search or an isolated sidecar, not the default Discord memory provider.

These results are historical benchmark evidence, not current live activation evidence. Do not claim OpenViking is active on the default profile from this record.

## External candidate roles

| Candidate | Appropriate role | Current recommendation |
|---|---|---|
| Letta | Long-running specialist state and archival memory | Conditional isolated sidecar; not canonical project truth |
| Mem0 | User preference/fact extraction | Lower priority for code architecture and versioned evidence |
| Graphiti/Zep-style graph | Temporal dependencies, ownership, and decision relationships | Future isolated experiment after local FTS |
| Cognee | Broad repository/document ingestion and graph retrieval | Possible later experiment; higher ingestion complexity |
| OpenViking | Hierarchical document/codebase retrieval | Search sidecar candidate; reject default auto-injection |
| Agent Zero | Autonomous execution/computer-use worker | Not a memory system; keep separate from memory design |

No provider should be described as “better” without comparing recall, freshness, cross-project contamination, provenance, token cost, latency, privacy, storage, and operational burden.

## Promotion table

| Knowledge | Destination |
|---|---|
| Owner preference or durable correction | `USER.md` |
| Invariant needed on almost every turn | `MEMORY.md` or a pointer |
| Architecture or accepted/rejected decision | Project profile, ADR, or evidence record |
| Reusable procedure or debugging method | Class-level skill/reference |
| Occasional stable project fact | Project-scoped cold index |
| “What did we discuss?” | `session_search` |
| Current runtime/service state | Fresh runtime evidence |
| Volatile task progress | Current session or handoff, not global memory |

## Acceptance gates for a provider candidate

1. Run in an isolated `HERMES_HOME` or equivalent profile; do not install into the live default environment first.
2. Use a versioned, sanitized corpus with held-out facts and wrong-project traps.
3. Prove ordinary turns do not receive a changing fact dump automatically.
4. Prove a held-out fact is returned only after an explicit search.
5. Measure warm-turn input, cache behavior, tool calls, latency, and storage.
6. Verify every returned fact contains project scope and source provenance.
7. Test stale, superseded, and conflicting facts; current source must win.
8. Keep provider acceptance separate from config activation, gateway reload, sidecar installation, and production effects.

## Known implementation planning pointer

The earlier token-efficient design plan is recorded at:

```text
/root/.hermes/plans/2026-08-19_083015-token-efficient-memory.md
```

Treat that path as historical planning evidence. Reconcile it with the current Hermes source, profile registry, and live configuration before executing any step.
