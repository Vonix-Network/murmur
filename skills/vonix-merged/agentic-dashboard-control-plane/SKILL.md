---
name: agentic-dashboard-control-plane
description: Use for dashboard agents with memory and bounded MCP.
license: MIT
author: Oro / Vonix
version: 1.0.0
category: hermes
---

<!-- provenance: hermes-oro:hermes/agentic-dashboard-control-plane sha256:2dac17e38786f0ff; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none -->
# Agentic dashboard control plane

## Use this skill when

- turning a dashboard chat into an operational or management agent;
- adding persistent memory, retrieval, MCP tools, or action execution to an admin assistant;
- choosing between a large context ceiling, hot prompts, a memory provider, or a seed corpus;
- binding a short-lived support/session token to tools without forwarding the token to upstream systems;
- preparing a staged read/propose/act rollout for a SaaS control plane.

This is a class-level control-plane skill. It complements `project-memory-architecture` for memory ownership and `hermes-mcp-integration` for MCP transport details; it does not replace either.

## Core decisions

1. **A context ceiling is capacity, not prompt content.** A `272000`-token ceiling may be a server-enforced maximum and an authorized UI setting, but ordinary turns retrieve the smallest sufficient evidence. Never fill the ceiling with the full Hermes prompt, all project memory, or an unbounded transcript.
2. **Operational “pretraining” means bootstrap, not fine-tuning.** Build a versioned seed corpus from current routes, permissions, schemas, tool registries, workflows, ADRs, and accepted operational records. Record provenance, revision/digest, freshness, truth label, privacy class, and project namespace. Keep model-weight training separate from memory setup and acceptance.
3. **Memory is a context layer, not authority.** Current source, configuration, executable behavior, and live runtime evidence outrank retrieved facts. Memory cannot authorize effects or accept a candidate.
4. **A support token authorizes an ephemeral agent session, not an upstream request.** Verify its hash, owner, expiry, revocation, role, scopes, project, and data-class ceiling server-side. Derive a caller envelope. Never forward support-token plaintext to an MCP server, provider, browser, log, memory store, or audit record.
5. **MCP is an allowlisted effector registry.** The model may call only server-declared tools with bounded schemas, permission flags, rate limits, result-size limits, redaction, timeout, and audit. It may not select arbitrary URLs, SQL, filesystem paths, shell commands, or route names.
6. **Management is tiered.** Read is automatic when authorized; propose produces a preview/diff and rollback plan; act requires explicit confirmation and scoped permission; destructive, public, credential, billing, deployment, DNS, irreversible, or broad production effects require separate owner authority and fresh verification.

## Layered architecture

| Layer | Contents | Default behavior |
|---|---|---|
| Hot policy | Compact identity, safety, authority, tool-use rules | Always loaded; stable and small |
| Canonical knowledge | Current project profile, repository records, schema, ADRs, permissions | Resolve project first; inspect live source |
| Seed corpus | Versioned operational facts and tool metadata | Ingest once with provenance; retrieve on demand |
| Cold memory | Project/version-scoped durable facts and decisions | Tools-only retrieval; no automatic dump |
| Session state | Recent support-token conversation and run metadata | Bounded by configured context budget; newest-first retention |
| Runtime evidence | Live database/API/service/tool results | Highest operational authority |

An external memory provider such as Mem0 is a candidate implementation for cold memory only. Benchmark recall, wrong-project retrieval, freshness, prompt tokens, latency, privacy, cost, and provenance before enabling it. Do not create a second authority.

## Token-to-MCP flow

```text
request + support token
→ hash lookup + owner/expiry/revocation check
→ ephemeral caller envelope
→ tool registry/schema/permission resolution
→ bounded MCP or in-process handler call
→ redact + provenance + audit metadata
→ model result
```

The bridge should prefer the narrowest existing internal route. For a loopback/HMAC MCP server, the backend may sign the request server-side or call the already-registered handler in-process, but the user token remains inside the authenticated control plane. A fresh MCP `initialize`, `list-tools`, and one safe read call are required before claiming usability.

## Bootstrap/seed procedure

1. Pin project, repository, version, branch, and current runtime identity.
2. Collect only safe metadata and approved documentation: routes, permission catalog, schema/read models, MCP registry and flags, operational workflows, and accepted evidence pointers.
3. Scrub credentials, hashes, cookies, support-token plaintext, connection strings, raw protected payloads, and unbounded transcripts before indexing.
4. Attach source path/URL, revision or digest, project namespace, truth label, freshness scope, privacy class, and supersession state.
5. Generate an idempotent seed manifest and a held-out benchmark set containing accepted, rejected, stale, and wrong-project facts.
6. Retrieve through explicit tools; do not inject changing facts into every request.
7. Reconcile retrieval against live source before any proposed or actual effect.

## Verification and rollout

Required gates for an operational successor:

- exact candidate pin and changed-path manifest;
- deterministic source, schema, authorization, and UI contract tests;
- context-budget tests proving newest-message retention and lower-bound rejection;
- support-token expiry, revocation, owner isolation, and replay-negative tests;
- MCP initialize/list-tools plus one safe read-only call;
- negative tests for arbitrary tool, URL, SQL, path, shell, and prompt-injection attempts;
- memory benchmark with recall, stale/wrong-project rate, latency, cost, token assembly, and provenance completeness;
- proposal/confirmation/rollback tests for every mutation class;
- independent read-only review of the exact candidate;
- canary rollout with management effects disabled until the relevant gates pass.

Use the rollout:

```text
offline seed and contract tests
→ disposable integration
→ read-only live canary
→ propose-only cohort
→ explicitly confirmed reversible actions
→ broader management cohort
```

Pause on missing effector, missing rollback, missing read-back, scope mismatch, privacy residue, route drift, repeated retry, SLO breach, or unresolved authority.

## The surface contract for an agent web app

An owner asking for "the full web app for our agent" means every pane has to do
something real. Treat a placeholder pane as a defect, not a scaffold.

- **Backend first, then the pane.** If there is no endpoint, there is no pane. Do
  not draw an empty box, a spinner that never resolves, or invented sample rows —
  build the endpoint (bounded, read-only, tested) and then the view. A pane that
  cannot fetch states the missing capability and the reason in an error colour, so
  the gap is visible instead of decorative.
- **Every value on screen traces to a fetch made by that pane.** Config, sessions,
  tools, node/edge counts, model identity — read them live. When a credential is
  part of the surface, report its **name and a boolean**, never the value.
- **Name what is not built.** Ship the honest list (no fleet spawn API, no mission
  store, no capture endpoint) in the report and, where relevant, in the pane. The
  owner can then choose the next endpoint instead of discovering the gap later.
- **Demo affordances are not features.** A supplied component that lets the user
  click through agent states, or ships a canned greeting and fake replies, is a
  showcase. In a product those states come from the turn lifecycle and the copy is
  the app's own.
- **Scope expectation is explicit.** "Full app" in this context means chat, voice
  in/out, live config/settings, sessions, a real workspace index, and room for
  fleet control, tool-call visibility, missions, logs and auth. Sequence by
  backend readiness, and say which of those the current build actually satisfies.

## Continuity: durable records need a surface, a persisted pointer, and an announcement

An agent app whose server keeps a full transcript can still feel like it deletes every
conversation. The data is rarely the problem — the client never surfaced it.

- **A durable record store with no pane is not resumable in practice.** Before designing
  sessions, curl the endpoints (`/api/sessions`, a transcript read by id, a create/new
  route, rename/pin/clear). If they exist, the work is a view, not a backend feature — say
  so rather than rebuilding storage.
- **Persist the active record id client-side.** Without it every reload starts a fresh
  conversation while the server still holds the old one, which is indistinguishable from
  data loss and is the single most common cause of "my conversation disappeared".
- **The create path must announce the id it minted.** A turn that silently adopts a new
  session id leaves the manager listing the wrong one; dispatch a named event
  (`zeon-turn-complete`-style) carrying session id, duration and stop reason so the pane can
  adopt it, list it, and drive telemetry from the same event.
- **Resuming restores messages, not model state.** Say that plainly instead of implying the
  agent's reasoning was restored.

## Transcript hygiene is a permanent cost, not a storage detail

Whatever the runtime appends to the transcript is re-sent on every later turn, so the shape
of one conversation sets the cost and readability of all of them.

- **Do not append raw tool output to the conversation.** Full fetched pages, base64 blobs,
  shell stdout and screenshot bytes stored as messages turn a six-message conversation into
  twenty-two and re-bill the blob on every subsequent request. Keep tool traffic as
  evidence-associated records and render it on demand; the transcript carries turns.
- **Filter by role when replaying into a UI.** Skip `system` and `tool` entries, and strip
  the injected recall preamble (the block beginning `[recalled-memory]`) — it is context the
  runtime injected, not something the owner said, and showing it makes the app look like it
  is talking to itself. State how many messages were restored after filtering.
- Measure it: compare `messages` against your filtered count in the same read. A large gap
  is the defect, not a cosmetic detail.

## Engine-bound DOM ids are a contract with no error path

When a rendering engine or voice module binds elements by `id`, a missing id does not throw —
the feature simply never works, silently. A shell rebuild that drops thirteen of those ids
paints a perfect orb that cannot be spoken to.

- Publish the required id list in the build brief as an explicit checklist.
- Gate on it mechanically, because a human checklist will be skimmed:
  `for id in <ids>; do grep -q "$id" index.html || { echo MISSING_ID:$id; exit 1; }; done`
- If a rebuild proposes collapsing an id, require a written justification in the report
  rather than a silent omission.
- The same applies to asset routes: a page that names `/ui/engine.js` 404s every guess at
  `/engine.js`, so serve and test the exact paths the markup declares.

## Pitfalls

- Do not call a large context window a memory system.
- Do not fine-tune a provider model merely to preload dashboard documentation when a versioned retrieval corpus is sufficient.
- Do not put the support token in an MCP payload, provider prompt, browser storage, memory record, or log.
- Do not let a model invent MCP tool names or bypass the registry with generic HTTP/SQL/shell tools.
- Do not let a vector similarity score prove freshness, permission, or correctness.
- Do not auto-promote every chat message into durable memory.
- Do not let retrieved memory authorize deployment, publication, messaging, credentials, billing, destructive work, or acceptance.
- Do not enable mutation tools before independent verification, explicit confirmation semantics, rollback, and live read-back exist.
- Do not report a deployed feature from a candidate-only seed manifest, source presence, build success, or service-active state.

## Report format

```text
Status: RECOMMENDATION | CANDIDATE | BLOCKED | VERIFIED
Candidate: <pin/digest or none>
Context: <ceiling, configured range, retrieval budget>
Memory: <layers, provider, seed manifest, provenance>
MCP: <registry, auth envelope, tool scope, verification>
Effect tiers: <read/propose/act/owner effect>
Evidence: <gates, tool probes, benchmark, live read-back>
Blockers: <exact items or none>
Owner action: <separate authority or none>
```

## References

- `references/dashboard-agent-memory-mcp-pattern.md` — concise session pattern for context ceilings, seed/bootstrap memory, support-token envelopes, and MCP tool gates.
