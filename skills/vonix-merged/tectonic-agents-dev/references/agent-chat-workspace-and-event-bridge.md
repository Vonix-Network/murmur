# Tectonic Agent Chat Workspace and Runtime Event Bridge

Use this reference when investigating or building a Tectonic Agents customer chat surface, agent training UX, tool-call display, clarification choices, proposals, approvals, or live run timelines.

## Core finding

Tectonic's agent conditioning is runtime training, not model-weight fine-tuning:

```text
shared SOUL / trust contract
  + role baseline skills
  + tenant memory and skills
  + shared KB / shared skills
  + fresh research and evidence
  + evaluation prompts and regression gates
```

Keep these layers distinct. Tenant-private memory must not enter the global KB directly. Tenant lessons are candidates that cross a scrub, residue scan, generalization, deduplication, and curator-promotion boundary. The platform Researcher is a global curator, not a tenant agent.

## Source-of-truth audit

Before proposing a Chat UI, inspect all four boundaries separately:

1. **Agent conditioning:** `SOUL.md`, role-training skills, tenant memory, shared KB/skills, and Researcher promotion.
2. **Execution:** the actual tenant Hermes invocation, enabled tools, trust-gate/plugin loading, and RPC method.
3. **Transport:** whether the runtime returns final text only or structured/streaming events.
4. **Rendering:** whether dashboard action cards are backed by live events or fixtures.

Do not infer a live tool timeline from a TypeScript type or mock fixture. Source presence, a healthy control plane, or a successful final response does not prove a tenant tool ran.

## The final-text trap

A tenant path built around `hermes -z` and captured stdout/usage can return a valid final answer while discarding the lifecycle needed for a rich UI:

- tool start/progress/complete
- clarification request and resolution
- approval request and resolution
- agent route/handoff
- evidence references
- blocker and resume state

Keep one-shot final-text mode as a safe fallback, but do not present synthetic tool cards as live execution. The primary product path needs an event-aware Hermes adapter or private gateway. Never reconstruct tool activity from prose after the run.

## Prefer Hermes-native event semantics

Hermes already provides reusable concepts for a web adapter:

```text
message.start / message.delta / message.complete
 tool.start / tool.progress / tool.complete / tool.output_risk
clarify.request / clarify.expire
approval.request
subagent and status events
```

Hermes clarification semantics support up to four explicit choices, a UI-supplied `Other` option, recommended-first ordering, and single- or multi-select. Preserve those semantics across Tecton surfaces instead of inventing arbitrary button behavior.

## Tecton run protocol

Expose a server-owned run envelope rather than `{message: string}` only:

```ts
type ChatRun = {
  id: string;
  conversationId: string;
  status:
    | 'queued' | 'planning' | 'awaiting_input' | 'running'
    | 'succeeded' | 'blocked' | 'failed' | 'cancelled';
  agent?: { id: string; label: string };
  target?: { kind: string; id: string; label: string };
  events: ChatEvent[];
};
```

Useful event classes are route, message delta/completion, tool start/completion, clarification request, proposal, approval request, evidence, handoff, blocker, and usage. Derive tool name, target, risk, authority, status, and candidate identity on the server. A browser choice must resolve to a validated choice ID or exact pinned candidate; it must never select an arbitrary tool or grant effect authority.

Use SSE for a simple server-to-browser event stream or WebSocket when the browser must send interactive responses on the same session. Persist a redacted event timeline with run IDs so reconnect/resume and audit are possible.

## UI surfaces that make the agent feel like a product

Keep chat as the center, then add structured objects around it:

- **Route card:** selected agent, role boundary, trust posture, and why it was selected.
- **Tool card:** human label, purpose, target, read/propose/act scope, running/completed state, duration, redacted args/result, and evidence links.
- **Clarification card:** clear question, 2–4 choices, recommendation, descriptions, multi-select where needed, `Other`, expiry, and resume state.
- **Proposal card:** exact target/candidate, expected effect, blast radius, rollback, evidence, missing gates, required authority, and specific next actions.
- **Handoff card:** orchestrator-to-specialist or developer-to-reviewer transition without exposing private chain-of-thought.
- **Evidence drawer:** sources, timestamps, logs, crash signatures, tests, artifact hashes, freshness, and blockers.
- **Honest terminal state:** completed, warning, awaiting input, awaiting approval, blocked, failed, or cancelled. A blocked state must name the missing gate and safe next actions.
- **Budget/readiness strip:** estimate, current credits, tenant cap, connector health, and hard-stop state.

The visual layer can be polished, animated, and themed, but animations must reflect real state. Do not use green success styling for fixtures, acknowledgements, or unverified effects.

## User-friendly agent training contract

Add UI-specific evaluation and prompt guidance to the common/role training layer:

- Explain prerequisites and expected results in plain language.
- Identify target name/link/ID before target-sensitive or expensive work.
- Narrate purpose before a tool call and summarize the result afterward.
- Offer bounded choices when a decision is needed; do not dump raw CLI commands.
- Separate preview, proposal, approval, execution, and verification.
- State what remains unverified and what the user can safely do next.
- Keep presentation preferences separate from trust, authority, and tool capability.
- Never expose secrets, raw provider plumbing, or private chain-of-thought.

Test these as behavior gates, not aesthetic preferences.

## Delivery sequence

Build one vertical slice first:

```text
user request
  -> route card
  -> real tool.start
  -> real tool.complete + evidence
  -> clarify card with 2–4 choices
  -> resumed turn
  -> final or blocked state
```

Then add proposal/approval cards bound to exact candidates, reconnect/resume, run history, artifacts/diffs, cost reporting, and training/evaluation views. Build the React visual shell with explicit fixtures if needed, but switch each fixture to a live event before calling the feature complete.

## Verification gates

- Prove the actual tenant process loads the event bridge, not just that source or unit files exist.
- Prove tool event ordering and idempotent run/event IDs under reconnect and retry.
- Prove payload redaction before persistence and browser delivery.
- Prove clarification responses resume the exact run and cannot widen scope.
- Prove approval is bound to the exact target, candidate, risk, and owner authority.
- Prove mock fixtures are absent from production builds.
- Run runtime tests, Rust/API tests, dashboard typecheck, browser accessibility/responsive checks, and a live tenant user-path test when a provisioned tenant exists.
- Report missing tenant runtime, connector, provider, or deployment gates explicitly; never promote a dashboard-only pass to live agent acceptance.

## Common pitfalls

- `ChatMessage.actions` or a mock action array is not a live tool protocol.
- A final answer that mentions a tool is not evidence that the tool ran.
- A button labelled `Run` is too broad; use a typed, scoped action such as `Approve this exact proposal`.
- User confirmation selects scope; it never authorizes deployment, mutation, credentials, billing, publishing, or destruction.
- Do not embed a raw CLI/PTY as the only customer surface when the product promise is a native agent workspace. Hermes TUI can remain useful for internal diagnostics or as a reference implementation.
- Do not expose the Researcher as a tenant agent or let a tenant write directly to shared learning tables.
