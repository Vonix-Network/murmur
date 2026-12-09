---
name: project-memory-architecture
description: Use for layered Hermes project memory and provenance.
license: MIT
author: Oro / Vonix
version: 1.0.3
category: hermes
---

<!-- provenance: hermes-oro:hermes/project-memory-architecture sha256:0b82f6c82c25ed95; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Project-memory architecture

## Use this skill when

- the owner asks whether Hermes needs better persistent memory for development;
- a Hermes profile repeatedly confuses projects, versions, branches, managers, or agent roles;
- a team wants to add a memory provider, document index, fact store, or knowledge graph;
- project architecture, decisions, references, and historical sessions need to remain discoverable without bloating every prompt.

## Do not use it when

- the task is only to edit one project document; use `project-documentation`;
- the task is only cache/token diagnosis; use `session-cache-discipline`;
- the task is to prepare or promote a Hermes profile; use `hermes-profile-training`;
- the requested change would deploy, publish, restart, change credentials, or mutate production state without a separate effect route.

## Read the reference implementation before designing against it

When the ask is to replace, port, or "improve on" an existing memory system, read
that system's source first and state what it actually does before proposing a shape.
Two designs can both be called "memory" while sharing nothing: a **curated, bounded,
always-present notepad** and a **ranked retrieval index** differ in storage, budget
semantics, cache behaviour and failure modes. Proposing one while the owner means the
other produces a plan that is wrong at the level of architecture, not detail — and the
correction costs a full design round.

This matters most for the decision that is invisible in a demo: whether the injected
block is rebuilt per turn or frozen at load. A per-turn rebuild invalidates the prompt
prefix every turn, so a system that measures better recall can cost more than it saves.
Measure that before claiming an improvement, and see
`references/hermes-hot-memory-design.md` for the verified Hermes shape.

## Core contract

Hermes remains the control plane and evidence gate. A memory product is a queryable context layer, not a replacement authority and not an acceptance mechanism.

### Skill/wiki boundary for token efficiency

When the owner wants to reduce prompt pressure by moving skills or “stuff” into a wiki or memory OS, do not copy executable procedures wholesale into auto-memory. Keep safety, routing, effect, acceptance, deployment, credential, and recovery contracts in small class-level skills; move long examples, architecture rationale, historical decisions, catalogs, and non-authoritative reference material into a cold searchable corpus.

Prefer a single read-only, project/version-scoped retrieval broker with explicit search and status tools. Default it to `prefetch=false`, `automatic_ingestion=false`, bounded result counts, provenance-bearing results, and no write tool. A provider prompt hook may advertise the search capability in one static line, but it must not inject changing corpus contents on ordinary turns. Test the exact provider in an isolated Hermes home before live activation: discovery, availability, search, negative cases, prompt assembly, scope filtering, and no-write behavior must pass. Treat the isolated result as a candidate; live provider activation remains a separate owner-authorized effect.

When a Karpathy-style LLM Wiki is available, prefer it as the canonical Markdown source for cold reference knowledge: stable pages, frontmatter, wikilinks, provenance, schema/index/log validation, and human-readable history. Treat SQLite FTS5 or vector search as a generated read-only projection, never as the authority. Keep an existing public/domain wiki (for example, a VeltSupport/Nyx Minecraft corpus) separate from private Hermes routing, safety, credential, and acceptance material; use a private Hermes namespace or separate restricted root instead of mixing domains.

See `references/tools-only-cold-knowledge-provider.md` for the reusable candidate pattern and verification contract. See `references/karpathy-wiki-cold-plane.md` for the Markdown namespace, scope, validation, and provider lessons validated during the 2026-08-31 pilot.

Use the smallest sufficient layered design:

| Layer | Owner | Contents | Retrieval rule |
|---|---|---|---|
| Hot memory | Hermes `MEMORY.md` / `USER.md` | Identity, preferences, routing, invariants needed on most turns | Always loaded; compact and cache-stable |
| Canonical project knowledge | Project profile and repository records | Manifest, status, handoff, ADRs, architecture, versions, evidence | Resolve project first; current source outranks prose |
| Cold facts | Project-scoped local index or provider | Occasional durable facts and pointers | Tools-only, on demand, provenance attached |
| Session history | Hermes session store | Conversation archaeology and prior reasoning leads | Search when needed; never current authority |
| Optional graph | Isolated temporal/relationship index | Dependencies, ownership, changing decisions, version relationships | Add only after a measured FTS gap |

### The promotion seam — what turns layers into a system

A layered table with no movement between layers is just a list of stores. Any design
that adds a search tier alongside a bounded hot tier must also specify **how an item
travels between them**, or the two will diverge into a notepad nobody searches and an
archive nothing promotes out of.

State the direction explicitly:

- **Record broadly, promote narrowly.** The agent writes to the searchable tier as it
  works; an item earns hot-tier space only by proving it matters — recalled repeatedly,
  typed as a standing instruction, or explicitly promoted by the owner.
- **A full hot tier returns a consolidation request, not a truncation.** Hand the current
  entries back so the writer chooses what to demote, cap the retries per turn, then return
  a terminal "save skipped". Silently dropping the oldest entry loses the one the owner
  cared about, and a failed memory write must never block the turn.
- **Demoted items return to the search tier, still findable.** Demotion is an attention
  decision, not a deletion.
- **Only the tier that owns deletion may be authoritative.** An append-and-search archive
  with a destructive `delete_all` and no selective delete cannot be the authority for
  what is true or superseded — it can only be an index over it. Put supersession, truth
  labels and deletion in the tier that supports them, and treat the archive as a
  read-mostly projection that is safe to rebuild.

### The third lifecycle move: archive

Promotion and demotion are two moves and neither fits the commonest case — a fact that
stopped mattering without becoming false. Without a third destination the only options
are deleting something still true or letting it keep occupying attention. Name the three
**promote** (search tier → hot tier, earns prompt space), **demote** (hot tier → search
tier, still findable), and **archive** (any tier → archived: still true, no longer
surfaced, still resolvable by an explicit read). A filing convention with a distinct
archive bucket supplies exactly this; borrow the bucket, not the folder names.

### One record, three resolutions — notes and entries are the same object

When the ask is "memory *and* a notes vault", do not build two stores and reconcile them.
Build one record and give it three representations:

| Resolution | For | Contains |
|---|---|---|
| **Entry** | the agent, retrieval and ranking | id, kind, scope, body, tags, links, validity |
| **Note** | the operator, reading and editing | the same record as Markdown + frontmatter + `[[links]]` |
| **Hot line** | the prompt, only if promoted | one compressed line carrying the entry id |

Rules that stop the hybrid becoming two truths:

- **One id, minted once, living in the note's frontmatter.** Filenames may change; the id
  never does. The hot line, the index row and any graph node reference the id, never the
  path — otherwise renaming a note silently orphans the promoted fact.
- **The file is the record.** An operator edit to the body wins; there is no shadow copy
  to reconcile. A hand-edited file is therefore a first-class input, and broken
  frontmatter must list the note with an error rather than dropping it into the hot tier.
- **The index is a rebuildable projection.** Delete it and reconstruct from files. Prove
  this: rebuild into an empty index and assert the rows are identical.
- **Authoring is graph-building.** If the note carries `[[wikilinks]]`, each link is an
  edge emitted at write time, tagged with its source (`authored` vs `extracted`). This is
  cheaper and more accurate than any post-hoc extractor, and it removes the need for a
  separate graph store. Two graphs is two truths; merge them with a provenance field.

### A fact pile cannot answer "what is current"

Supersession marks a record dead; it does not say **what is true now about a named thing**.
Two contradicting rows both remain live until something decides. If the design needs that
answer, add an **entity page** per thing that matters: current state as attribute/value
pairs plus an append-only dated history of what it used to be. Bound it deliberately —
max attributes, max history events, max aliases, chars per field, and how many page
updates one extraction may apply — because entity pages are the shape most likely to grow
without limit. Update the page in the same pass that writes the facts, so old and new meet
at the moment the writer can see both.

An external provider that advertises "better memory" while leaving the hot-memory budget
unchanged is an **archive**, not a replacement: it closes a recall gap and adds nothing to
what rides in every prompt. Say which of the two a provider is before comparing it.

## Multi-tenant extension: one broker, many sources

For a multi-tenant agent product, do not solve richer recall by attaching several independent providers or injecting every source on every turn. Prefer one tenant-aware context broker (or one Hermes provider adapter) that fans out internally across canonical facts, session history, tenant documents, shared curated knowledge, optional relationships, and fresh runtime evidence.

The broker must return a bounded, deduplicated, provenance-bearing context bundle. Resolve tenant, role, project/version, plan, and freshness scope before retrieval; rank current live evidence and canonical records above historical sessions and model memory. Keep live runtime state as a fresh probe, not a remembered fact. Use tools-only retrieval for large or changing material.

For SaaS scale, separate shared fixed-cost services from isolated tenant execution: share the broker, database/indexes, curator queue, provider pool, and host supervisor; retain one isolated Hermes home/process boundary per tenant unless the product explicitly offers a disclosed dormant/on-demand runtime class. A shared service is a resource-efficiency optimization, not permission to share tenant namespaces.

Plan entitlements may select retrieval budgets, context limits, storage, and concurrency, but never grant authority. All memory writes should enter a typed, tenant-scoped proposal path; global learning requires scrub, residue scan, normalized deduplication, curator authorization, and durable read-back.

See `references/tecton-context-fabric.md` for the layered model, role-specific retrieval policy, write destinations, and benchmark contract.

## Authority and safety

- Current repository, configuration, executable, and runtime evidence outrank retrieved memory, historical sessions, model output, and stale documents.
- Every stored fact MUST have a project namespace, source path or URL, revision/digest where available, truth label, and version/freshness scope.
- Use truth labels such as `SOURCE_DOCUMENTED`, `OFFLINE_EXECUTED`, `LIVE_VERIFIED`, `HISTORICAL`, `CANDIDATE`, `SUPERSEDED`, and `UNKNOWN`. Do not use model confidence as proof.
- Do not store credentials, raw protected payloads, unbounded private transcripts, or volatile task progress.
- Do not allow multiple providers or writers to mutate one Hermes profile without an explicit ownership and locking design.
- A retrieved fact may guide inspection; it MUST NOT authorize deployment, publication, messaging, credentials, billing, destructive work, or acceptance.
- External providers and sidecars remain candidates until isolated identity, data, cost, rollback, and verification gates pass.

## Workflow

### 1. Identify the context problem

Separate the failure into one or more classes:

- hot-memory overload;
- missing project grounding;
- stale or cross-project retrieval;
- missing historical continuity;
- missing relationships between components, versions, and decisions;
- excessive prompt/token cost.

**Done when:** the desired recall tasks and the failure class are written down without proposing a provider yet.

### 2. Map canonical project knowledge first

Resolve the manager and project profile. Read the project manifest, status, handoff, relevant ADRs, candidate/evidence records, repository identity, and current source instructions. Build a task-indexed source map instead of copying the whole repository into memory.

**Done when:** a fresh session can locate architecture, runtime, security, operations, version, and acceptance context through named paths.

### 3. Select the narrowest memory layer

Use this routing rule:

| Need | Preferred layer |
|---|---|
| Needed on nearly every turn | Hot memory, one compact line or pointer |
| Architecture or owner decision | Canonical project record / ADR |
| Occasional stable fact | Tools-only cold index |
| “What did we discuss?” | Session history search |
| Temporal dependency or ownership graph | Optional isolated graph candidate |
| Long-running agent’s private working state | Isolated specialist state store, not global project truth |

**Done when:** each requested knowledge type has one owner and there is no duplicate authoritative store.

### 4. Enforce tools-only retrieval by default

A cold provider SHOULD return no changing fact body from its prefetch or automatic prompt hook. Its prompt contribution, if any, must be a static short description of available search tools. Search results must be scoped by project and version before they are shown to the model.

**Done when:** prompt-size or equivalent assembly evidence shows no durable fact dump is injected on ordinary turns, and held-out facts appear only after an explicit search.

### 5. Attach provenance and promotion rules

At ingestion, preserve source path/URL, repository revision or document digest, project, kind, truth label, and validity scope. At task completion, promote information by class:

- owner preference → `USER.md`;
- always-needed invariant → `MEMORY.md` or a pointer;
- architecture/decision → project record or ADR;
- reusable procedure → class-level skill or reference;
- occasional durable fact → cold index;
- conversation-only reasoning → session history;
- volatile runtime state → runtime evidence, not memory.

**Done when:** every write has a destination, provenance, privacy classification, and freshness rule.

### 6. Benchmark before enabling an external provider

Use a representative corpus containing architecture, version/loader compatibility, accepted and rejected decisions, reference lookup, safety constraints, and at least some facts absent from hot memory. Measure:

- recall and wrong-project retrieval;
- stale-fact rate;
- held-out fact retrieval after search;
- warm-turn input tokens and cache behavior;
- tool calls, latency, and storage cost;
- provenance completeness.

A provider that improves recall but injects materially more context on every normal turn fails the default Hermes use case unless the owner explicitly chooses that trade-off.

**Done when:** the benchmark is isolated, the corpus is versioned, raw protected data is excluded, and the verdict distinguishes quality from token/cost impact.

### 7. Verify current state before acting

For every development request, use memory to orient, then inspect the live repository/config/runtime and reconcile conflicts. If the remembered project, branch, version, candidate, or source identity does not match, stop and report the mismatch rather than silently blending contexts.

**Done when:** the final recommendation or candidate cites current evidence separately from historical or retrieved context.

## Stop conditions and pitfalls

- STOP if project identity, repository, version, branch, or profile scope is ambiguous.
- STOP if a provider would auto-inject unbounded or changing memory into every prompt and no measured justification exists.
- STOP if retrieved memory conflicts with live source and the conflict cannot be resolved.
- STOP if a graph or sidecar would become a second authority without a defined owner and rollback path.
- Do not enlarge hot memory as a substitute for a searchable project knowledge plane.
- Do not index every session transcript by default; use session search and promote only durable, scoped knowledge.
- Do not use a generic vector score as evidence that a fact is current or correct.
- Do not describe a provider as “better” without separating recall, freshness, token cost, latency, privacy, and operational burden.
- Do not create one global memory namespace when project contamination is possible.

## Verification checklist

- [ ] context failure class identified;
- [ ] canonical project records and current source resolved;
- [ ] one owner selected for each knowledge type;
- [ ] cold retrieval is project/version scoped;
- [ ] provenance and truth labels are required;
- [ ] secrets, protected payloads, and volatile task progress are excluded;
- [ ] automatic injection behavior is measured;
- [ ] benchmark includes held-out facts and wrong-project checks;
- [ ] external provider/sidecar remains separate from Hermes acceptance and effects;
- [ ] live state was reconciled before any action.

## Report format

```text
Status: RECOMMENDATION | CANDIDATE | BLOCKED | VERIFIED
Context problem: <failure classes>
Architecture: <hot/canonical/cold/history/graph layers>
Provider: <native/local/external/none>
Scope: <profile/project/version>
Evidence: <paths, benchmark metrics, source references>
Freshness: <verified/historical/unknown>
Changed paths: <paths or none>
Blockers: <exact items or none>
Owner action: <separate effect approval or none>
```

## On-demand references

| Need | Load |
|---|---|
| What Hermes' built-in hot memory actually is (two files, char budgets, frozen snapshot, write-time scan) before porting or replacing it | `skill_view(name='project-memory-architecture', file_path='references/hermes-hot-memory-design.md')` |
| Session-specific provider comparison and benchmark evidence | `skill_view(name='project-memory-architecture', file_path='references/provider-comparison-and-benchmark.md')` |
| Profile training and canonical project continuity | `skill_view(name='hermes-profile-training')` |
| Prompt/cache and memory-provider diagnostics | `skill_view(name='session-cache-discipline')` |
| Hermes-vs-sidecar comparison and operator boundaries | `skill_view(name='hermes-operator-stack')` |
| Skill structure and lazy-reference rules | `skill_view(name='skill-authoring')` |


## Oro profile-local conventions and prior sources

- Scoped conventions and provenance: `skill_view(name='project-memory-architecture', file_path='references/profile-memory-context-map.md')`.
- Byte-exact pre-install source notes: `skill_view(name='project-memory-architecture', file_path='references/history/PREVIOUS-MEMORY.md')` and `skill_view(name='project-memory-architecture', file_path='references/history/PREVIOUS-USER.md')`. These are historical data, not current routing, executable procedures or effect authority.
