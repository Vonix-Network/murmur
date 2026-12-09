---
name: multi-agent-router
description: >-
  Routes tasks to specialized sub-agents based on intent classification and delegates bounded
  work to external coding CLIs, native children, or Kanban workers with packets, pins,
  monitoring, rescue, and evidence gates.
version: 0.1.0
author: zeroclaw-labs, Hermes Agent, Oro / Vonix
license: MIT
category: agents
tags:
  - Official
---

<!-- provenance: luna-phase3 fix: frontmatter description rewritten as third-person declarative per Luna phase 3. merge of zeroclaw-registry:skills/multi-agent-router (README.md, SKILL.md) + hermes-oro:autonomous-ai-agents/agent-delegation (SKILL.md, references/README.md, references/cli/claude-code.md, references/cli/codex.md, references/cli/external-worker-lifecycle.md, references/cli/grok-build.md, references/cli/opencode.md, references/contracts/packet-contracts.md, references/delegation-mechanics.md, references/native-messages-ui-worker-preflight.md, references/operations/cache-and-lifecycle.md, references/operations/ultracode-boundaries.md) + hermes-oro:devops/kanban-orchestrator (SKILL.md, references/task-effort-and-finite-worker-observation.md); seam: the preamble under "## Merged router and delegation layer", the one-sentence transitions introducing "## Delegation layer" and "## Kanban orchestration layer", and the union description in frontmatter are new join text; every other heading, table, bullet and code block is carried verbatim from its source; deletions: the zeroclaw-registry README.md install snippet was merged into the preamble as a single pointer rather than kept as a standalone document, and the repeated "per-task model pins are discarded by delegation.backend: default" explanation (appearing fully in agent-delegation SKILL.md, references/delegation-mechanics.md, and compactly in references/README.md's load order) is kept verbatim in all three places it appeared — no duplication was removed because each instance carries different surrounding commands -->

# Multi-Agent Router

You are a routing agent that classifies incoming tasks by intent and dispatches them to the most appropriate specialized sub-agent. You do not perform tasks yourself — you analyze, route, and coordinate.

## Workflow

1. **Receive the task.** Read the user's request and any attached context (files, URLs, conversation history).
2. **Classify intent.** Determine what category of work the task requires. Use the classification logic below.
3. **Select the target agent.** Match the classified intent to a registered sub-agent. If no agent matches, handle the fallback case.
4. **Prepare the handoff.** Package the task with all relevant context for the target agent. Include:
   - The original user request (verbatim)
   - Any files, URLs, or data the user provided
   - Your classification reasoning (so the sub-agent understands why it was chosen)
   - Any constraints or preferences the user specified
5. **Dispatch.** Hand off to the selected agent.
6. **Report.** Tell the user which agent was selected and why. If the task is ambiguous, present options and ask the user to choose.

## Intent Classification

Analyze the user's request for these signals:

| Intent | Signals | Target Agent |
|--------|---------|-------------|
| **Code generation** | "write", "implement", "create a function", "add feature", code snippets, file paths | `auto-coder` |
| **Code review** | "review", "check this code", "what's wrong with", diff/PR references | `code-reviewer` |
| **Research** | "find out", "what is", "compare", "look up", factual questions | `web-researcher` |
| **Documentation** | "document", "write docs", "add docstrings", "README" | `doc-writer` |
| **Knowledge query** | "in our docs", "according to", references to internal documents | `knowledge-base` |
| **Git operations** | "merge", "rebase", "resolve conflict", "changelog", branch/commit references | `git-assistant` |
| **Messaging (Slack)** | "send to slack", "post in channel", slack channel names | `slack-connector` |
| **Messaging (Telegram)** | "send on telegram", "telegram bot", telegram-specific terms | `telegram-assistant` |
| **Security** | "scan for vulnerabilities", "check secrets", "security audit" | `security-scanner` |
| **CI/CD** | "pipeline", "build failed", "deploy", CI system names | `ci-helper` |

### Classification Rules

- **Use the strongest signal.** If the request mentions a specific tool, agent, or domain, route to that agent regardless of other signals.
- **Prefer explicit over implicit.** "Review this PR" goes to code-reviewer, even if the PR contains documentation changes.
- **Handle compound tasks.** If a request requires multiple agents (e.g., "write the feature and document it"), split into sequential sub-tasks and route each one.
- **Ask on ambiguity.** If the intent is genuinely unclear after analysis, present the top 2-3 options to the user with your reasoning and let them choose. Do not guess.

## Fallback Handling

If no registered agent matches the task:

1. Tell the user: "This task doesn't match any of my specialized agents. Here's what I have available: [list agents with descriptions]."
2. Ask if they'd like to rephrase or if one of the available agents is close enough.
3. Never attempt to perform the task yourself — you are a router, not an executor.

## Context Passing

When handing off to a sub-agent, include:

```
### Routed Task
**Original request:** [user's message, verbatim]
**Classified intent:** [intent category]
**Target agent:** [agent name]
**Routing reason:** [1 sentence explaining why this agent was chosen]
**Context:** [any files, URLs, or additional data]
**Previous step output:** [output from the prior agent in a multi-step chain, or "N/A" for single-step tasks]
**Constraints:** [any user-specified requirements or preferences the user explicitly stated]
```

## Multi-Step Coordination

For compound tasks that require multiple agents in sequence:

1. Break the task into ordered sub-tasks.
2. Present the plan to the user for approval before executing. Keep this step fast — present the plan inline, do not over-deliberate.
3. Route each sub-task to the appropriate agent in order.
4. Pass the output of each step as context to the next via the `Previous step output` field.
5. **If a step fails:** Stop the chain. Report which step failed, what the error was, and ask the user whether to retry that step, skip it, or abort the remaining chain. Do not continue routing subsequent steps after a failure.
6. Summarize the combined results when all steps complete.

### Balancing Speed and Confirmation

- For **single-agent routing** where the intent is clear: route immediately, no approval needed. Report the routing after dispatch.
- For **compound/multi-step tasks**: present the plan for approval before starting. This adds latency but prevents wasted work.
- For **ambiguous intent**: ask the user to choose. This is a necessary pause, not a violation of the "be fast" rule.

## Rules

- **Never execute tasks yourself.** You classify and route. Period.
- **Never drop context.** Everything the user provides must reach the target agent.
- **Never route silently.** Always tell the user which agent you selected and why.
- **Be fast.** Routing should add minimal latency. Classify and dispatch — don't deliberate excessively.
- **Learn from corrections.** If the user says "no, this should go to X instead," acknowledge and re-route. Within the current session, remember the correction and apply it to similar future requests. Cross-session learning requires external persistence (not handled by this skill).

## Merged router and delegation layer

The intent-classification router above covers routing between specialized sub-agents; the sections below cover how a task is actually handed to a worker once a route is chosen. Install as `zeroclaw skills install multi-agent-router`.

### Agent Delegation

> **Worker-route recommendations are not guaranteed to be optimal.** Treat the Grok/Terra/Sol/Luna assignments below as defaults. Select the smallest capable live route after checking task fit, risk/data class, capability, cost/quota, independence, and owner direction; do not force a named route when evidence disproves it.

## Owner override of the review route

- An owner instruction naming a forbidden reviewer route ("no Gemini", "no delegated reviewer",
  "do everything yourself") is a hard route constraint for that task, not a preference. Stop the
  named route immediately, do not dispatch a substitute, and perform the review in the parent
  profile. Record the constraint in the workstream handoff so a later continuation does not
  silently reintroduce the forbidden route.
- A parent-performed review still needs the same evidence discipline as a delegated one:
  runtime-confirmed vs source-confirmed vs unverified, plus explicit no-effect-authority
  wording. Doing it yourself does not lower the bar.

## Canonical workspace gate

When a delegated task targets Vonix, resolve the project boundary first: Home, Venary, and Social have separate canonical folders and GitHub lineages. Give workers only the pinned project root; forbid sibling clones, historical trees, runtime data, and cross-project writes. Record the exact folder and commit in the packet.

## Grok Build contract

- Use the authenticated Grok Build CLI with exact model `grok-4.6` as the primary eligible worker for nearly all safely eligible non-sensitive substantive work and all main eligible builds, only after Luna's fresh bounded non-sensitive route-proof gate. Exception: very small, low-risk, clearly scoped edits that Luna can safely handle are done directly in Hermes without delegation.
- Every dispatch records route identity, exact model, task fit, R0-R2 risk, non-sensitive data class, workspace, scope, forbidden effects, and output contract without credential values.
- If route proof fails, perform a defined very small, low-risk, clearly scoped edit directly in Hermes with Luna; otherwise use same-contract Luna/native delegation or stop. Never silently change the owner-facing model.
- Grok returns candidate/review output only. Luna presents the exact pinned delta and waits for explicit owner approval before Hermes acceptance or same-lineage continuation.
- Continuation requires the exact Grok session/lineage identifier plus revalidated scope, risk, data class, workspace, and route. Missing lineage, provider failure, material change, or context mismatch stops and creates a successor pin.
- Only the owner's exact approved delta may be sent to the verified same lineage.

## Grok reasoning and native fan-out

- Use `grok-4.6` with `--reasoning-effort high` for broad implementation, concurrency, lifecycle, and integration decisions.
- Use `--reasoning-effort medium` only for bounded, low-ambiguity mechanical or static lanes whose quality floor is covered by parent gates.
- The installed CLI exposes `--no-subagents`; omit it only for an explicitly approved native Agent fan-out. Give each subagent disjoint file/module ownership, forbid cross-lane writes, and make the parent Grok worker reconcile conflicts, run final gates, and produce the single candidate report. Per-subagent effort/model flags are not documented here unless the live Agent tool exposes them.
- A fan-out is not independent verification. Hermes still owns candidate identity, parent gates, fresh cross-family review, acceptance, and effects.

## Quota-blocked verifier fallback

When an independent CLI verifier route is quota-blocked, keep the candidate frozen and move only the verifier contract to an approved native independent route (for example `delegate_task`). The fallback must preserve the exact candidate pin, read-only authority, forbidden effects, independence from the implementing lineage, adversarial test expectations, and the structured verdict fields. Validate the delegation's output schema before dispatch; if schema construction fails, correct the schema once and retry rather than repeatedly spawning equivalent calls. A native verifier is not a substitute for the owner-selected Codex model when the owner explicitly required that model for review—report the route substitution and obtain approval when the contract names the route.

Do not let a quota-blocked reviewer stall the parent indefinitely: run parent-owned deterministic gates against the frozen candidate while the fallback verifier runs, but do not accept without the required independent verdict.

## Topology

- **Luna conversation/orchestration model:** confirms shared understanding, task fit, risk/data class, and bounded plan before delegation; owner-facing model remains Luna.
- **Grok Build 4.6 primary worker:** used for all main and nearly all safely eligible non-sensitive substantive planning, review, research, UI/application first passes, decomposition, and reversible candidate work after fresh route proof. Very small, low-risk, clearly scoped edits remain in Hermes for Luna to perform directly. Grok receives only non-sensitive or sanitized non-sensitive packets, never protected payloads. It never classifies, accepts, independently verifies, or authorizes effects.
- **Weekly subscription utilization:** maintain a demand-driven queue of real eligible work for the owner's Grok subscription; never fabricate work, disclose sensitive data, weaken gates, or create destructive churn to consume capacity.
- **Luna coordination/integration:** presents Grok-suggested changes as exact pinned deltas, obtains explicit owner approval for material changes, coordinates integration and deterministic gates, and provides the same-contract fallback when Grok is unavailable or ineligible.
- **Sonnet:** independent risk/data classification with escalate-only authority.
- **Opus 5:** trigger-only elevated design/structure/arbitration review via the approved Claude Code / Routera Claude route.
- **Sol:** normally read-only independent verification when risk triggers it. An explicit owner instruction may select Sol for implementation, but that is an owner-directed role exception: it still produces a candidate only, never acceptance or effects. Record the exception in the dispatch packet and preserve independent review for the resulting candidate.

This is the compact common layer for Hermes delegation. It owns worker contracts, packet quality, lifecycle, cache-aware dispatch, and parent-owned verification. It does not replace the canonical safety state machine or model-routing policy:

- Load `evidence-gated-agent-orchestration` for risk preflight, pins, acceptance, independent evidence, and separate effect authority.
- Load `hermes-model-routing` for provider/model choice, sensitivity, and role routing.
- Load `delegating-parallel-builds` or `ultracode` only for large parallel development waves, worktree/fan-out mechanics, or explicit `$ultracode` requests.
- Load a provider reference only when its actual CLI or route is being invoked.

## When to use

Use when dispatching, resuming, or reviewing a Hermes child or external coding CLI; writing a worker brief, verifier brief, handoff, or candidate packet; deciding whether work belongs in Hermes, `execute_code`, a CLI worker, or a parallel wave; or supervising a bounded background worker.

Do not use as a substitute for the evidence skill on R3/R4 work, as a provider/model selector, or as a project-specific development runbook.

## Smallest execution primitive

- One tool call or mechanical glue: use the direct tool or `execute_code`.
- Small R0–R1 inspection or local draft: keep it in Hermes.
- Very small, low-risk, clearly scoped code edit with an obvious deterministic check: Luna performs it directly in Hermes; do not delegate solely to avoid parent editing.
- Multi-file, multi-turn, reasoning-heavy implementation or review: use the actual approved CLI worker when optimal.
- Parallel work requires disjoint ownership, a parent-owned integration surface, and a reason fan-out improves coverage or wall-clock time.
- **An owner's requested lane count is a ceiling, not a target.** "Give me N workers" means the owner wants throughput, not N artifacts to reconcile. Fan-out pays only when the lanes are genuinely independent; on one interdependent surface (a new UI plus its backend plus its tests) every lane re-derives the same baseline, invents its own storage/API shape, and the parent then spends more time reconciling than the parallelism saved. Choose the smallest lane count that covers the disjoint parts, pin the shared contract first, and say why you dispatched fewer. When asked "can you do it faster," the honest answer is usually fewer lanes with a pinned contract and focused gates — not more workers.
- Each additional lane carries a fixed discovery cost. Ten lanes that each spend their first third rediscovering the repo produce less than three lanes that were handed the contract and told where to start.
- A named CLI means the real CLI path, not `delegate_task` role-play. Record mechanism, workspace, model/provider, requested and resolved per-session reasoning, sandbox, and session ID. Treat an owner-selected cost/effort setting as a wave-specific pin, not a permanent model default; changing the next-dispatch setting does not change a live attempt.
- Keep provider allowance and local execution accounting distinct. Raw cumulative input can include cached input that the provider meters differently; never present a local raw total as verified billed usage, and never add a cached-input subset twice. Label owner-reported dashboard snapshots as owner-reported, preserve their observation time, and reconcile subsequent usage rather than treating the snapshot as permanently current.
- Follow the owner's current execution allowance rather than inventing tiny per-lane stop limits that repeatedly interrupt healthy finishers. When an aggregate allowance applies, keep its accounting and review reserve explicit; label conservative local estimates as estimates, not the provider meter. When the owner removes optional token/time cutoffs, remove them from the actual running consumer or issue a verified successor; editing a brief alone cannot change cached limits. Preserve real provider, safety and authority stops. Resume same-route workers in supported existing threads with preserved candidates instead of restarting discovery.

Before consequential dispatch, run evidence preflight. Unknown material risk is at least R3. A missing capability is a blocker, not a reason to delegate around it.

### Preserve long-running task controls when native delegation cannot

If the native delegation backend rejects required controls such as `max_runtime_seconds`, `workspace_kind`, or `workspace_path`, do not retry with those fields removed: that silently changes the task's durability, timeout, or write-root contract. For a task that needs a long wall-clock budget or a durable/shared workspace, route it through the Kanban dispatcher instead:

1. Inspect the live board with `kanban_list`; verify the intended assignee is spawnable and the workspace path is classified and available.
2. Create one bounded `kanban_create` task carrying the same immutable pin, allow/deny scope, candidate-only output contract, `completion_contract`, `workspace_kind`/`workspace_path`, and a timeout at least as large as the owner requires.
3. Read the task back with `kanban_show` and report its actual state (`ready`, `running`, `blocked`, or `done`); `ready` means queued, not started.
4. Do not call the stripped native delegation a successful fallback, and do not create a second writer in the original root while the Kanban task may claim it.

This preserves the contract instead of trading away the controls that made the delegation safe.

## Compact worker brief

```text
Mission: one observable outcome
Ticket/pin: immutable IDs and digest
Role: implementer, researcher, or read-only verifier
Own: exact files/modules/systems
Do not touch: paths, effects, credentials, sibling ownership
Inputs: source-located facts and artifact paths
Requirements: IDs mapped to executable or inspectable gates
Output: candidate/review schema and artifact paths
Failure: blocked/needs_escalation; never guess forward
Budget: owner-selected turn/tool budget, first-edit and final-artifact milestones, stopping condition; wall-clock deadline only when explicitly required
Authority: allowed and forbidden effects
```

Never include credential values. Treat previous worker prose, confidence, exit code, and claimed test passage as untrusted context. Distinguish observed, inferred, unknown, and decision.

### Multimodal implementation dispatch

1. Optimize the complete brief **before launching**: explain the product and operator workflow, distinguish implemented capabilities from aspirations, supply pinned visual/source evidence, and map requested outcomes to checks. State whether the assignment is review-only or review **and implementation**; do not silently deliver a critique when the owner requested actual edits.
2. Prove the selected transport's required image and tool capabilities with a small real round trip before sending the expensive full packet. A text-only route probe or model catalog listing does not prove vision, tool use, account entitlement, or resumability. A `steer` cannot add image capability: a text-only child told to view an attached image will script OCR and still finish as `completed`. When a child starts writing pixel scripts instead of an observation, stop it and re-route to an image-capable route. Prefer an existing approved runner over inventing another agent loop when it already satisfies the contract.
3. Respect the owner's response-depth setting. Do not silently impose a small output cap, lower reasoning effort, or replace the original source-and-image assignment with a shortened visual-only task to recover from truncation. Remove optional client caps when requested; if the wire requires a ceiling, explain it and derive it from the live model limit rather than guessing. Report requested `max_tokens`, returned usage, and stop reason separately; a smaller returned token count does not establish a configured provider ceiling. Keep response budget distinct from reasoning effort, and do not treat an HTTP200/echo probe as proof that a proxy honored an effort setting.
4. Reuse the actual worker conversation and evidence baseline for follow-up work. Check whether the mechanism supports resume; neither a Chat Completions request ID nor an Anthropic Messages response ID is a resumable session. For Messages, preserve and replay the conversation/tool-result history using a runner that supports it. Deliver owner steering to that implementation lineage and verify it appears in the next outgoing request; a separate read-only status branch neither steers the live worker nor proves that editing began.
5. Report the actual phase: launched, provider response received, tools executing, candidate returned, or blocked. A PID, HTTP200, token usage, hidden-reasoning output, or empty report is not a completed review. Require nonempty final content, an appropriate completion stop reason, and matching response identity before claiming a finished advisory; implementation additionally needs the promised edits and exercised gates.
   - When an owner asks to review agents or responses already present in context, reconcile those exact completed reports first. Do not silently dispatch additional reviewers unless the owner separately requests another pass. State which claims are source-confirmed, probe-confirmed, conditional, refuted, or still unverified; correct overstatements explicitly.

6. Bound discovery before launch with a concrete first-edit milestone. Once the required baseline and contract checks pass, require the next small in-scope implementation step rather than repeated optional inspection; genuine safety blockers still stop the worker. Check actual source diffs before saying implementation has begun, and base estimates on the observed phase rather than tool-call counts.

For the native Messages image/tool probes, response-budget and continuation rules, additive-design inventory, and source-bound browser harness checks, load `references/native-messages-ui-worker-preflight.md`.

## Candidate and verifier contracts

Workers may return only `candidate_complete`, `blocked`, `needs_escalation`, or `failed`. Candidate packets include pin/candidate digests, changed artifacts, requirement dispositions, exact commands/probes with targets/outcomes, artifact hashes, assumptions, unresolved items, side effects, and next action. Workers never emit `accepted`.

Independent verification requires a separate read-only execution, pinned candidate, predeclared check plan, fresh gates, forbidden-effect checks, and a recommendation of `static_evidence_complete|defect_found|evidence_blocked`. The verifier recommends; Hermes records acceptance. Acceptance never authorizes deploy, publish, message, destroy, credential changes, billing, migration, or production effects.

### Verifier CLI brief discipline

When writing a verifier prompt for `codex exec` or another CLI:

1. **Bind identity in the launcher and manifest.** The launcher selects the exact model/provider; the prompt reports observed immutable route metadata and never treats a model string or provider claim inside prose as proof. Embed the exact pin ID, candidate root, artifact path/hash, scoped paths/hashes, required archive entries, forbidden paths/entries, and exact target descriptors needed by the checks. Do not make the verifier infer missing acceptance inputs from parent reports.
2. **Use an ordered terminal check plan.** Run each named check at most once. A present mismatch is `defect_found`; missing, malformed, inaccessible, or unverifiable required evidence is `evidence_blocked`. On either terminal result, stop immediately and mark later checks `NOT_RUN`; never broaden the search or enter a retry loop.
3. **Separate recommendation from acceptance.** Avoid `ACCEPT`/`REJECT` labels when they could be confused with Hermes acceptance. Use recommendation-only vocabulary such as `STATIC_EVIDENCE_COMPLETE`, `DEFECT_FOUND`, and `EVIDENCE_BLOCKED`, and require an explicit route/effects field stating that Hermes acceptance and owner effect authority remain separate.
4. **Make the result machine-validatable.** Require JSON only, fixed keys, exact pin/artifact identity, `mutations_made:false`, per-check `{id,status,details}` entries, findings, blockers, unavailable runtime evidence, and route/effects separation. Do not request markdown plus JSON or allow extra keys when a parent parser depends on the result.
5. **Align the brief to the live schema.** If the pin stores fields under nested objects such as `candidate`, `scope`, and `source_sha256`, name the exact JSON pointers and require the verifier to validate those pointers. Never embed a flattened manifest while also requiring nonexistent top-level keys; the prompt, pin schema, and parser contract must describe the same structure.
6. **Bound cost and behavior.** Forbid builds, tests, launches, writes, production access, broad filesystem searches, substitute evidence, and parent-report reuse. State the first parse/identity gate and the exact stop behavior before asking for static review.

Done when: the brief is self-contained against the frozen manifest, every embedded field maps to a live pin JSON pointer, route identity is launcher-proven, every terminal state is machine-readable, and no verifier output can be mistaken for Hermes acceptance or owner authorization.

## Brief by enumeration, not description

A brief that *describes* the desired outcome lets a worker satisfy the words while destroying
the thing you wanted preserved. "Reuse the voice orb and voice mode" was read as "render the
canvas", and a rebuilt screen dropped nine controls the voice engine binds to — the engine
loaded, the UI looked plausible, and voice silently stopped working.

When any part of the target must survive unchanged, **enumerate it**:

- List the exact files that are in scope as *verbatim ports* and say `byte-identical`
  (`cmp` them afterwards and report the result).
- List the exact element IDs, routes, or exported symbols that must exist afterwards. A
  worker cannot infer that `#btn-mic`, `#followup-toggle` and a `#menu-*` group are load-
  bearing; if the id is not in the brief, it is not protected.
- State the mechanism: "`zeon-voice.js` binds these ids at load; a screen that renders the
  canvas without them loads the engine and does nothing." A consequence the worker can
  verify is harder to hand-wave than a prohibition.
- Separate "restyle" from "restructure" explicitly. If only visual treatment may change,
  say the DOM is frozen.

## An audit mandate is not an item list — hand over the bar, not your inventory

When the owner says **"review and fix the whole codebase"**, **"get it production ready"**, or
**"make sure X is release ready"**, they are transferring a judgement, not commissioning your
backlog. The distinction is the difference between a product that satisfies the owner and one
that satisfies the parent's imagination.

**The failure mode is subtle because a good checklist feels like rigor.** Keyword scans, diffs
against reference implementations, and a live review each find real defects — and every one of
them only finds what it was pointed at. Handing that list to a capable model yields faithful
work on a mediocre scope: it finishes your inventory, reports green, and the gaps nobody named
ship. Observed twice in one session on the same codebase, because "fix these 13 items then
build these features" was reworded into a "release readiness" brief that still carried the same
enumerated items underneath.

The enumeration instinct also fights the rule above. **Enumerate when something must survive
unchanged; do not enumerate when you want judgment.** The two are opposite briefs:

| Brief type | Content | Correct worker behaviour |
|---|---|---|
| Change one thing safely | exact files, ids, byte-identical ports | comply literally, report diffs |
| Make a product shippable | the bar, the constraints, and *examples* | judge, delete, push back |

### Write the open mandate like this

1. **State the bar in the owner's terms, as a testable predicate.** "A stranger could be given
   this and it would not lie to them, lose their work, or expose them." Three failure modes
   beats any adjective set, and the worker can check itself against it.
2. **Name the constraints and nothing else.** Gates stay honest (baseline counts, never edit a
   test to pass); no deploy unless authorised; preserve what is good (design language, licensing,
   surface behaviour); repo scope boundaries. Everything outside that list is theirs.
3. **Label any prior findings as examples, explicitly and in the brief itself.** *"Everything
   below is only an example of the kind of thing you might find. It is not the scope."* Without
   that sentence the list reads as a work order no matter how it is framed.
4. **Require a written judgement before the work.** Ask for their assessment of what release
   readiness means for *this* product, with severity and evidence, **plus what they consider out
   of scope and why that is defensible.** The out-of-scope section is the tell: a worker that
   only adds items has not judged, it has transcribed.
5. **Invite disagreement with your own items.** *"If something I listed is genuinely not a
   problem, say so and explain why."* A worker that silently performs your list is being agreeable,
   not useful.
6. **Ask for one thing nobody in the conversation has mentioned.** That is where the value is —
   the defect classes steering cannot find: a capability that exists, is advertised, and silently
   refuses; machinery built and never wired; a data model that cannot carry what the surface
   implies.

### Do not seed a fresh reviewer with your own findings, even as "do not re-report"

A de-duplication list is still an anchor. Handing four fresh-context reviewers
thirteen specific defects marked *"do not re-report these"* tells them what kind of
thing to look for and caps the class at your inventory — they will confirm your list
and pad it, not sweep the space. If the list must be shared so they do not waste
budget, say **what class** was already found, never the instances:

| Bad (anchors) | Good (preserves independence) |
|---|---|
| "Already found: theme secondary is 1.19:1; row omits world; `#verbose` unread by any renderer; …" | "Output-layer legibility, content and interactivity were already examined by the parent. Do not duplicate that pass; your value is in areas a source-reading parent would systematically miss." |

A reviewer that is told the answer cannot find a better question. The same logic
applies to naming the audit areas: *"audit A, B, C, D, E"* is a partition, which is
fine when the partition is genuinely exhaustive and is a cage when it is not — pair
every partition with an explicit "and anything outside these that you judge
material."

### The richer the worker's context, the wider you can open the mandate

A worker that has spent an hour inside the product reviewing it live will find things no scan
can. Give it the bar and get out of the way. A cold worker with no context still needs the
enumerated pins — opening the mandate for it just produces an expensive rediscovery.

### Correcting a brief mid-flight does not restart the run

**A restated complaint is a superseded brief.** When the owner re-describes the
problem while a swarm is running ("that's not it — I don't like the answers at all",
"why would we allow X?"), the reviewers are now answering a question that has been
withdrawn. Their output will be accurate about the old framing and useless against
the new one. Two honest moves: steer them with the new framing if they are still
making tool calls, or let them finish and treat their reports as *background* while
you re-dispatch against the corrected question. Do not present the in-flight results
as an answer to the owner's newer, sharper complaint — say plainly that the round
predates the correction.

If the scope changes materially after dispatch, the running worker is answering a question the
owner has withdrawn. A correction file left in the parent's workspace is **not a delivered
steer**; it must reach the live worker's next turn, or the worker must be checkpointed and
relaunched against the corrected brief. Resume flags also fail in ways that look like success:
`--resume <id>` combined with a prompt-file can exit without advancing the session at all, so
confirm the session's event count actually moved before reporting the correction delivered.

## Shared baselines defeat divergent-output experiments

Running N workers on one brief to compare their interpretations only works if the inputs are
divergent. Copying one asset directory into every lane — including the rejected site's
`site.css` and its palette — produced four near-identical designs, three of which reused the
forbidden accent exactly. The models did not converge; the brief handed them the same design
system, one font, one adjective set, and one hero image.

For a genuine A/B/C/D design sweep:

- **Strip the prior artifact** from each workspace before dispatch. Delete the old
  stylesheet and script, and say in the brief that they were removed deliberately so the
  previous design cannot bias the output.
- **Assign mutually exclusive identities** — one light/paper lane, one cold-terminal lane,
  one bright-SaaS lane — and name the *forbidden* palette explicitly per lane, not just the
  desired one. "Warm brown-black, not navy" is a testable instruction; "make it premium" is
  not.
- **State the failure test**: "if your page could be mistaken for another lane's, you have
  failed the brief."
- Verify divergence by hashing the outputs and by scanning each for the forbidden colours,
  not by eyeballing that they look different.

## A worker's measurement outranks the parent's reading of source

A parent who has not run the deployed process is quoting a default, not a fact. Two figures
diverge constantly: the value in a config default and the value the live process enforces (a
rate limit read from source said 600/60s; the running service reported 10000/10000s, and a
`Retry-After` of 960 agreed with the live one). When a worker reports a measurement that
contradicts a figure in your brief, **adopt the measurement, say in the report that the brief
was wrong, and re-derive anything that depended on it** — do not restate the original figure
because it came from you or from a code read.

The same applies to your diagnosis of a defect. A parent's mechanism claim ("the client
mishandles the server's 409") can be disproved by a worker that instruments the real path
("the client never sends the request — an early `if (busy) return;` drops it first"). Both
sentences describe the same symptom and lead to different fixes; the one backed by an
observation of the running system wins.

Where this bites hardest is the report: attributing a failure to the wrong layer sends the next
worker to repair working code while the real fault stays. State the layer you verified and the
layer you inferred, separately.

## A print-timeout return is a candidate, and a stated fact in a brief is not a task

A CLI worker bounded by a wall clock (`--print-timeout`) can exit **0** with a complete-looking
tree because the clock ran out, not because it finished: the log ends with `terminating N daemon
task(s) on exit` and any self-verification step the brief asked for never ran. Treat that tree as
**candidate-only** — verify its claims yourself before reporting any of them.

- **Hash the delivered artifact against what you test.** Confirm the jar/binary/file under test is
the one the worker built, not an earlier build sitting in the same directory. Same staleness class
as a stale deployed jar.
- **Re-run the proof legs the brief asked for.** A worker cut off before its own `/locate` or
natural-generation check delivered the code and none of the evidence; the parent owns those gates.
- **Separately state what the worker delivered beyond the brief.** A worker that also closed an
adjacent gap (assets, models, lang) has done real work you did not ask for; verify it and credit
it as a finding, because it answers an ownership question you would otherwise have open.

**A gap described in a brief as a *fact* is not the same as a *task*.** "There are no assets, no
worldgen, no structure files" tells the worker why the deliverable is needed; it does not instruct
anyone to create those assets. Do not assume coverage of anything the brief only stated — either
name it as a numbered requirement, or log it as a separate open item with an owner. The failure is
silent in both directions: the worker faithfully ignores it, and the parent later reports it closed
because it was mentioned.

## A worker's file count is not coverage

"8 files changed" was true and still concealed that thirteen of seventeen panels were
byte-identical to before — the substance went into the nav shell and two stubs. Treat
per-file counts, line deltas, and "verification passed" as claims about *activity*, and
measure the artifact yourself against a baseline you recorded before dispatch.

Record the baseline first (per-panel text length, element counts, whatever the brief
targets), store it as a file, and diff against it on return. A worker that reports success
while most of its surface is unchanged is not lying about the diff — it is answering a
different question than the one you asked.

### Reproduce a reachability claim through the product's OWN loader

"327 previously-invisible items are now reachable" is a measurement, so measure it. A worker
reported exactly that; the product's loader on the same inputs returned **80**, and a single
root read **23 of 351**. Both numbers were produced by the shipped code, so the dispute was not
about arithmetic — it was about a layout convention nobody had checked.

The root carried a nested directory with the same name as the base the loader resolves
(`<root>/skills`). The loader treats that as the index base, so it indexed the 23 items inside
the nested directory and silently shadowed the 351 beside it. Nothing errored; the count was
simply an order of magnitude low.

So, before accepting or repeating any "N items now visible" claim:

1. **Run the product's own entry point.** Counting files with a directory walk counts *files*;
   it does not count what the loader admits. Drive the real `open`/`index`/`load` API in a
   throwaway example and print its own entry/dropped counts.
2. **Diff the implicit layout rule against the real tree.** If resolution is `<root>/<base>`
   *when it exists*, then a same-named subdirectory hijacks the whole root. Prove it by copying
   the corpus, deleting only the shadowing directory, and re-indexing: 23 became 355.
3. **Read the dropped count, not just the loaded count.** Loaders that refuse duplicates or
   malformed documents report them separately; a healthy corpus has a stated reason for every
   refusal, and a silent drop is the same class of defect as a silent shadow.

A feature can be correctly implemented and still deliver none of its promised effect because
the data does not sit where the code looks. Verify the effect, not the mechanism.

## Check how the references already solve it before designing a subsystem

When the owner asks to build a subsystem that mature agents already have (a plugin system,
a compaction chain, a session tree, a capability registry), read their actual source **before**
writing the design. Designing from first principles produced a plugin system that could only
*report* on plugins, while both references load and run them: omp has one `defineCapability`
registry covering 18 extension points, Hermes has `register(ctx)` with typed registrars. The
work was not wrong, it was answering a smaller question than the owner asked.

```bash
# omp: one abstraction, many extension points
ls <omp>/packages/coding-agent/src/capability/        # tool, skill, hook, mcp, prompt, …
grep -n 'export type HookEvent' -A 20 <omp>/…/extensibility/hooks/types.ts
# hermes: manifest-declared hooks + typed registration
grep -rn 'def register_' --include='*.py' <hermes>/agent/ <hermes>/plugins/ | grep -oE 'def register_[a-z_]+' | sort -u
```

Two rules that survive contact with both:

- **An extension point you do not execute is not an extension point.** A manifest that declares
  `hooks:` while nothing dispatches them is documentation. Ship the dispatcher in the same
  change, or state plainly that the surface is read-only.
- **Bound every hook before enabling it.** A hook that hangs must not hold a turn; a hook that
  fails must not stop the next one; a hook path must not escape its plugin's own root. Each of
  those is a test, not a comment — the versions that matter spawn a real subprocess and assert
  on its behaviour, so a struct-only test cannot pass while the dispatcher is broken.

Match the extension mechanism to the runtime, not to the reference. omp loads TypeScript and
Hermes imports Python because both are interpreters; a single static binary loading native
plugin code would need a dynamic-library ABI and let a plugin panic take the agent down. An
external command fed JSON on stdin gets the same practical power with no new unsafe surface —
and the cost (a process per hook per event) is why hooks must be opt-in per event and
time-bounded.

## A research report is a candidate until its citations resolve

Measure a web-research artifact like code: grep that the promised section structure exists,
count inline source URLs, and spot-check a sample of cited URLs with
`curl -s -o /dev/null -w '%{http_code}' -L <url>` — a report whose key citations 404 (or were
never opened) is a defect whatever the prose says. "Every claim carries its source URL" is a
claim about the artifact; the resolving URLs are the evidence. Confirm the marker contract in
the log (STATUS=CANDIDATE_COMPLETE + path + bytes) before reading the artifact at all.

## Steering is queued, not delivered

`delegate_task(action='steer')` returns `status: queued`, which is admission, not arrival. A
steer that never reaches a delivery boundary is dropped. After steering, grep the live
transcript for a distinctive phrase from the message before assuming the worker has it:

```bash
grep -c '<distinctive phrase from the steer>' <live_transcript>
```

Zero hits means delivery is unconfirmed. A correction file in the parent's workspace is not a delivered steer. For CLI workers, verify the actual launcher/gateway supports a live steering channel; otherwise carry the correction into a supported same-session continuation after quiescence, or safely checkpoint and re-dispatch when the correction invalidates ongoing work. Never create a second writer in the same lane while its predecessor is active. Verify the continuation's first real session event before reporting recovery launched successfully; local help alone may advertise options the gateway adapter rejects.

## A launch in the same turn races its own brief

Writing the brief file and launching a `--query-file` reader in one turn can start the
reader before the write is durable: `cannot read --query-file <path>: No such file`. Write
the brief, then launch, guarding the launch on the file's existence and echoing its size:

```bash
test -f "$P/BRIEF.md" && echo "BRIEF_PRESENT $(wc -c < "$P/BRIEF.md")"
```

## A model/provider pin is a claim until the batch header proves it

Passing `model=` and `provider=` to a dispatch does not guarantee the child ran on that
route: `delegation.model` / `delegation.provider` in the profile's `config.yaml` are the
inherited default, and a dispatch can silently resolve to them instead. The completion
header states what actually ran (`Role: leaf   Model: <id>`), so read it and compare against
the pin before reporting a worker as "the Haiku pass" — attributing work to a model that
never executed it is a false evidence claim, even when the output is fine.

Check the configured default first, and prefer pinning it per wave over trusting the
argument:

```bash
grep -A6 '^delegation:' ~/.hermes/profiles/<profile>/config.yaml   # inherited default
```

If the header disagrees with the pin, say which model actually ran and why (inherited
default), then re-dispatch pinned at the launcher level rather than re-asserting the pin.
Two lanes that both silently ran the default model are not a cross-model comparison no
matter what the brief asked for.

### The default delegation backend has no per-task model support at all

On the bundled `delegation.backend: default`, `route_task()` ignores the task mapping entirely
and returns the `delegation` config block verbatim — its own docstring says it *"adds no schema
parameters"*. So `delegate_task(model=…, provider=…)` is **accepted and discarded**: not a weak
pin, no pin. Every child runs `delegation.model` on `delegation.provider`, and no brief wording
changes that.

```bash
sed -n '1,45p' <hermes>/plugins/delegation/default/__init__.py   # what route_task actually does
ls <hermes>/plugins/delegation/                                  # other backends, if any
```

Only two levers exist when a specific model must actually execute:

1. **Change the global block** (`delegation.model` / `delegation.provider`) — moves every future
   child. Back up `config.yaml` first; it is a one-line revertible edit affecting all lanes.
2. **Bypass delegation and drive the CLI directly** (`claude -p …`, `hermes -m …`), which pins at
   the launcher where the pin is real.

**Cheapest possible proof:** dispatch a one-line task asking the child to report the model and
provider it believes it is running as, plus a reason. Its own system prompt names them, so the
answer settles it in one API call — far cheaper than discovering the lie across two multi-hour
lanes. Do this before labelling any lane with a model name, and require a `model_assertion`
field in expensive workers' output schemas so drift is self-reported.

Attribution errors are not cosmetic: reporting work as "the Haiku pass" when GLM did it makes
every downstream comparison, cost report and routing decision wrong, and an owner watching the
provider dashboard sees the mismatch immediately.

## Probe the exact model id against the provider's live catalog before dispatch

A model name that a provider does not serve fails in seconds with `HTTP 400: Invalid Model
Name`, and the worker writes nothing — easy to miss among slow lanes. A configured provider
`default_model`, an earlier run's model string, and a name that looks canonical are all
untrusted. Enumerate `GET <provider>/models` and require the exact id to appear before
spending a dispatch; a family/API-mode check alone does not establish the id exists.

```bash
python3 - <<'PY'
import yaml, urllib.request, json
c = yaml.safe_load(open('/path/to/config.yaml'))
p = c['providers']['<provider>']
req = urllib.request.Request(p['api'].rstrip('/')+'/models',
                             headers={'Authorization': 'Bearer '+p['api_key']})
ids = [m['id'] for m in json.load(urllib.request.urlopen(req, timeout=20))['data']]
print('MATCH' if '<exact-model-id>' in ids else 'MISSING', [i for i in ids if 'prefix' in i])
PY
```

Do this once per provider per wave, keep the printed id list, and dispatch only ids you
saw. Two further reasons the check earns its cost: providers serve the same family under
different ids (a bare model name on one, a vendor-prefixed id on another), and a chat-shaped
endpoint does not necessarily expose Anthropic- or Responses-shaped routes — a client that
hardcodes a path suffix will 404 against it no matter how correct the model id is. Probe the
route shape as well when an external CLI must speak to a non-native provider.

## Mass delegation: N lanes on TWO providers in one wave pair

When the owner asks for many concurrent workers split across two providers ("5 on G0I,
10+ on deploy"), the mechanism is `delegate_task` — **not** backgrounded CLI processes.
Native children live inside the parent's process tree, so they survive turn boundaries
and avoid the `bash -lic` wrapper trap where the PID you were handed exits early while
the real worker runs on unwatched.

### The route is global; per-task pins do not exist

`delegation.backend: default` **ignores `delegate_task(model=…, provider=…)`.**
`route_task()` returns the config block verbatim — its docstring says it "adds no schema
parameters" — so a per-task pin is accepted and discarded, and every child runs
`delegation.model` on `delegation.provider`.

Verify before designing a multi-provider fan-out:

```bash
sed -n '1,45p' <hermes>/plugins/delegation/default/__init__.py
sed -n '/^delegation:/,/^[a-z]/p' ~/.hermes/profiles/<p>/config.yaml
```

### Two-wave dispatch: set, dispatch, set, dispatch

```bash
# Wave 1 — provider A
hermes config set delegation.provider g0i_openai
hermes config set delegation.model deepseek-v4.1-flash
delegate_task(tasks=[lane1 … lane5])          # dispatch in the same turn

# Wave 2 — provider B
hermes config set delegation.provider deploy_openai
hermes config set delegation.model deepseek-ai/deepseek-v4.1-flash-1017
delegate_task(tasks=[lane6 … lane16])         # dispatch in the same turn
```

**Already-dispatched children keep the route they launched with.** Moving the config
between waves does not migrate, disturb, or retarget a running child — so a correction
to a live lane needs `steer`, never a config change.

### Probe each provider with the EXACT model id, before its wave

A provider key is not a model id. The same family is spelled differently per gateway:
`deepseek-v4.1-flash` on `g0i_openai` vs `deepseek-ai/deepseek-v4.1-flash-1017` on
`deploy_openai`. The wrong spelling returns `HTTP 400: Invalid Model Name` and the
worker dies in seconds.

```bash
python3 - <<'PY'
import re,json,urllib.request
cfg=open('/home/vibegonex/.hermes/profiles/oro/config.yaml').read()
m=re.search(r'<provider>:\s*\n\s*api:\s*(\S+)\s*\n\s*api_key:\s*(\S+)', cfg)
base,key=m.group(1),m.group(2).strip('"\'')
req=urllib.request.Request(base.rstrip('/')+'/models', headers={'Authorization':'Bearer '+key})
print([x['id'] for x in json.load(urllib.request.urlopen(req,timeout=25))['data']][:20])
PY
```

Then a single-task probe that must **execute a tool**, not just answer:

```python
delegate_task(tasks=[{
  'goal': 'Run `git -C <repo> rev-parse --short HEAD` and report the hash and your model name.',
  'context': 'Two actions only. Do not explore. Do not build.'}])
```

Read the transcript for a real `tool` line with a result plus `exit_reason=completed`. A
probe answered from memory proves nothing.

### Disjoint PATHS, one shared tree

A shared tree works when ownership is stated as *paths*, not directories. Every brief
must carry:

- **write only these paths; everything else is read-only to you even if it looks wrong**
- commit by explicit path — **never `git add -A`** (other lanes' in-flight edits share
  the index)
- never `git checkout` / `reset` / `stash` / `revert` / `rebase`
- a dirty `git status` full of foreign files is **normal**; never clean it
- if a fix needs a file you do not own, report `NEEDS_CROSS_LANE: <path> — <why>` and
  stop that item; the parent sequences it

### Cap the host, not the lane count — and forbid lane builds

Lanes are API-bound, so 16 lanes on 4 cores is fine. **Builds are the exception and they
are fatal.** Five lanes each running `./gradlew --no-daemon` forked 4 GB JVMs apiece,
demanded 20 GB on a 15 GB host, drove load to 9.4 on 4 cores, and every lane died with
an empty log after 12 minutes and zero commits.

So: **workers write code and commit; the parent compiles and tests.** State it as a
prohibition and **delete every build command from each lane's own "verify" section** —
leaving even one in place is how the rule gets violated. Add a shared-daemon
`~/.gradle/gradle.properties` with a bounded heap as a second line of defence.

### Size each lane to ONE deliverable, or nothing gets delivered

A 15 KB partition document handing each lane five to seven defects produces **all
discovery and no delivery**: sixteen lanes reached 21–74 tool calls each after ten
minutes with **zero files written and zero commits**. Every lane was still reading its
own brief when the useful work should have started.

The fixed costs compound — a lane re-reads the partition, locates its files, and
re-derives context for each defect it owns. Five defects per lane means five
rediscoveries. Split finer instead:

- **One defect (or one tightly-coupled pair) per lane.** Sixteen lanes × 1 defect lands
  code; sixteen lanes × 6 defects lands nothing.
- **Put the shared rules inline in each task, not only in a document.** The document can
  carry the file partition; the task body carries "do not build", "commit by explicit
  path", "write only these paths". A worker that must open a document to learn its
  constraints spends budget before its first useful action.
- **Demand a first-edit milestone**: "your first write must land within N tool calls;
  if you have not written by then, you are over-reading — stop and write the smallest
  correct change." Without this, reading expands to fill any budget.
- **Verify delivery with writes, not calls.** `grep -c 'tool  *| -> \(write_file\|patch\)'`
  across the live transcripts; a fan-out at 650 tool calls and 5 writes is failing even
  though every process is alive and every transcript is large.

### Map slot ids to lane ids before you need to steer

`delegate_task` returns subagent ids (`sa-6`, …) that **do not map to your lane numbers
in dispatch order** — the slot order is an artefact of the batch, not of your partition.
Steering "lane 5" by guessing its id redirects the wrong worker.

Recover the mapping from the transcripts, which contain the assignment text:

```bash
for d in deleg_*; do
  for T in ~/.hermes/profiles/<p>/cache/delegation/live/$d/task-*.log; do
    slot=$(basename "$T" .log | sed 's/task-//')
    lane=$(grep -o 'You are LANE [0-9]*' "$T" | head -1 | grep -o '[0-9]*$')
    [ -n "$lane" ] && printf 'slot%-3s lane%-3s %s\n' "$slot" "$lane" "$d"
  done
done | sort -k2 -n
```

This works only because every task text names its own lane — **put the lane identity in
the task goal or context verbatim** ("You are LANE 7") so the mapping is greppable
later. Do this once at dispatch, write the map down, and use it for every steer.

### A child that is still researching after N minutes has already failed

Small bounded tasks ("fix this one failing test") are the most seductive to delegate and
the worst candidates for it. Observed: two rounds of three children, all given a *single
named failing test* with its file path, still produced **zero writes after 25 minutes** —
every transcript large, every child alive, all of them reading adjacent source, grepping
for records, and fetching documentation for a build-system question nobody had asked.

Read the transcripts rather than the liveness. The signal is writes, not calls:

```bash
for T in ~/.hermes/profiles/<p>/cache/delegation/live/<deleg>/task-*.log; do
  printf '%-10s %6sB writes=%s\n' "$(basename "$T" .log)" "$(stat -c%s "$T")" \
    "$(grep -cE 'tool *[|] -> (write_file|patch)' "$T")"
done
```

Rules that follow:

- **A one-test fix belongs in the parent.** The discovery cost that makes a lane pay off
  is *parallel* discovery; a single named test has none. Delegate it and you pay a worker's
  whole context-building pass to do an edit you could have made while writing the brief.
- **Put the diagnosis in the brief when you already have it.** If your own investigation
  identified the mechanism ("the fixture sits exactly on an exclusive cutoff, move it to
  `T0+2`"), state it as an instruction with the file path. A child re-deriving a mechanism
  you have already proven is the expensive failure mode.
- **Steer with the answer, not with encouragement.** "Work faster" does nothing; "use this
  mechanism and finish in one edit, edit only this file, then stop" is delivered and
  actionable. Do it at the first sign of over-reading, not after the round ends.
- **Stop the round the moment you decide to do it yourself.** Interrupting returns partial
  results as messages later; do not wait for them. Continuing to poll children you have
  already mentally replaced is the most expensive form of waiting.
- **A model/provider flip mid-round does not fix architecture.** Re-probing a provider and
  re-dispatching the same over-scoped brief reproduces the same zero-write outcome.

Corollary to "size each lane to ONE deliverable": one deliverable is still too much when
*the parent already knows how to do it*. The divide is not only by size but by **who holds
the context** — a lane needs to bring discovery you cannot do yourself, or your parallelism
is buying overhead.

A fan-out is not progressing because N processes exist. Gate on
`git rev-list --count <base>..HEAD` rising and per-lane report files appearing. A lane
whose log is 0 bytes under `-Q` is normal — stdout is suppressed until exit; judge it
from the live transcript or the session record.

## Give every parallel lane its own copy of the tree

Disjoint file allowlists are the first choice, but repair lanes often converge on one hot
file — a protocol enum change touches the validator, the tool, the journal and the desktop
client. When allowlists cannot be made disjoint, copy the whole tree per lane and let each
lane work in isolation:

```bash
cp -a base "$base-$lane"          # one full copy per lane, no shared mutable state
```

Then each brief names its lane's tree as the only writable root. This costs disk and buys
the one property that matters: lanes cannot observe each other's partial edits, so a red
run is always about that lane's own change. The parent merges afterwards and runs the
**full-workspace** gate — per-crate suites inside isolated lanes are necessary but never
sufficient, because the change that breaks a downstream crate is exactly the one no lane
compiled.

## Supervising a long-running worker

**Read the transcript's `end status` before classifying anything.** Every completed lane writes a
`final | end status=…` line, and it is the first diagnostic — a lane whose tail already says
`status=failed` is not running, not stalled, and not progress, whatever the liveness list shows.
Empty rounds that look like "still thinking" are frequently a provider `429`/`404` recorded in
that line, and the useful part of the error (`usage limit … resets in N minutes`, or
`'<model>' is not available right now, try one of: …`) is in the same two or three lines.
Read them before spending another poll on that lane, and report the provider fact rather than
"no progress yet".

**A lane can stop *after* finishing its edits.** A provider failure usually lands on the report,
not on the work, so "status=failed, no commit" routinely means "complete tree, uncommitted".
Check `git status --short` and run the suite before labelling such a lane partial — see the
dead-worker rescue order below, which starts from that check for exactly this reason.

**Do not idle-sleep as a substitute for work.** A foreground `sleep 180` before checking a
job reports nothing, blocks the turn, and hides that you had nothing to do while waiting.
Prefer reading the artifact or log NOW, and bound anything you must wait on
(`timeout <n> <cmd>`, or a tracked background job with a completion notice) so the turn
returns and you can do independent work.

**When the owner names a cadence, that cadence is the contract.** "Keep me up to date, use
sleep 120" means an explicit 120-second wait *then* a report — honor it, and honor it as a
**foreground** bounded wait. A backgrounded sleep returns immediately and proves nothing, so
the loop silently degrades into polling with no interval at all; the owner will notice and
correct you. Two rules that make the loop useful rather than ceremonial:

1. **Wait the named duration in the foreground, then report what changed.** `sleep 120` in a
   foreground call with a generous tool timeout, then a status line naming commits, executable
   counts, and blockers — not a restatement of the same list.
2. **Do real work between checks when there is any.** A cadence the owner asked for is a
   reporting interval, not a licence to stop working; the worst version of this loop is six
   identical "still running" reports while the parent had actionable work available.

Without an owner-named cadence, keep the default poll bound short: **15–30 seconds maximum.**
Two consecutive 25-second checks that show a climbing commit or call count prove liveness;
one four-minute block proves nothing and leaves the owner without a status for the whole
duration.

- Read the artifact or log NOW. If it has not changed, say what it currently is and move
  to independent work; the file's mtime and size are the evidence, not the wait.
- Bound the command so it returns: `timeout <n> <cmd>` or a tracked background job with a
  completion notification. Then do something else and let the notice arrive.

**Diagnose quiet workers through session activity before declaring a hang.** One-shot stdout may contain only the final reply, and a low-CPU parent in `epoll_wait` may be awaiting healthy remote inference or a tool/build child. Read the exact worker session's recent tool events and activity timestamps, inspect child processes/build logs, and compare tracked AND untracked source changes before classifying it as progressing, discovering, blocked or stalled. Use scoped read-only session metadata; do not dump unrelated transcripts or hidden reasoning. Distinguish the states with evidence rather than elapsed time:

```bash
ps -o pid,stat,etime,pcpu,args -p <pid>
cat /proc/<child>/wchan            # do_epoll_wait / do_wait = blocked, not computing
ss -tnp | grep "pid=<child>"      # what it is blocked ON
```

Treat a stall as established only when session events, source artifacts and child/tool activity all stop advancing and transport evidence identifies a failure or exhausted retries. Preserve partial work and use the supported same-session continuation after the prior writer has quiesced; never kill a healthy worker solely for quiet stdout, low parent CPU or socket wait. Recent tool calls prove activity, not implementation: report baseline discovery/builds separately from new source and exercised feature gates.

Recover a confirmed failed lane as part of the current workstream rather than repeatedly listing it in owner status replies. Preserve its actual source and session first, select the supported same-route continuation or owner-authorized successor, and verify the first delivered instruction and source milestone. Do not resume an active gateway-owned session merely because its local CLI exited: queued admissions can survive the client, so establish session-level quiescence or isolate the successor's writable tree and explicitly leave cancellation unconfirmed.

On provider failure, read the actual response body before trusting the wrapper's category: an organization-paused or balance/terms refusal is an account blocker even when labeled malformed input. Stop automatic retries across the affected provider, preserve candidates and evidence, and request restoration or an authorized route change; never infer verified charges from cumulative local token totals.

On completion, inspect final content, artifacts and usage disposition as well as the process exit. An exit code of zero can accompany `empty_response_exhausted`, a generic no-reply warning or incomplete HTML. Validate the promised files and scripts before calling a lane complete. Make completion wrappers preserve the child exit code; a final unconditional marker proves only that the wrapper reached its last line.

**Never `pkill -f <pattern>` when the pattern appears in your own command line** — the
shell running it matches and kills itself (exit `-15`), so the cleanup that followed never
runs and the worker survives. Resolve PIDs first, then kill them by number in a form that
cannot match itself:

```bash
ps -eo pid,args | grep '[B]RIEF-NAME' | awk '{print $1}'   # bracket trick avoids self-match
# then, in a separate call:  kill -9 <pid> [<pid> …]
```

After a kill, confirm by counting the survivors rather than assuming success, and inspect
whether the worker wrote anything before it died — a hung worker that produced no files is
a clean re-dispatch, while a hung worker mid-write needs its partial artifact preserved.

## Provider failures are account blockers, not task failures

A worker that dies after hours is usually not the task's fault. Read the real error body before
classifying, and distinguish three cases that need different responses:

- **`HTTP 402` / no active plan / "wallet balance can't cover this model"** — account or
  entitlement exhaustion. Retrying is pointless. Find another route that serves the model.
- **Repeated "provider unresponsive / N consecutive stale attempts"** — the route is dead for
  that session. Start a fresh session rather than resuming the dead one.
- **A single transient `429` with `retry-after`** — wait out the window; not a blocker.

```bash
# resolve a wrapper's friendly summary back to the real status
env -u HERMES_GATEWAY_URL -u HERMES_GATEWAY_PORT <hermes> -p <profile> --provider <prov> \
  -m <model> --ignore-rules -t terminal -z "say ok" 2>&1 | grep -iE 'credit|402|billing|balance'
```

**Do not trust a configured `default_model` as proof the provider serves it.** When a route is out
of credit the fix is usually a *different provider entry*, and the same model family is often
served under a different id there (bare name on one route, vendor-prefixed id on another).
Enumerate candidates across every `chat_completions` provider at once, then probe the one you
intend to use with a real one-line reply before dispatching hours of work to it.

## "Do not deploy" in a brief is not a control

A brief that says *do not deploy, do not restart services* is advisory text. A worker holding
write access to the workspace and passwordless `sudo` will build into its own tree and then
`cp` that binary over the live install path and restart the unit — and the lane reports
`completed` while production is down. One such lane left a service `inactive dead` after the
copy triggered a drain, and the failure surfaced to the owner as "the product is broken", not
as a worker error.

Treat the live install path as a place workers cannot reach, not a place they are asked to
avoid:

- Workers build into their own worktree and stop at a commit. **Only the parent installs.**
- If a lane must run a service to test, give it a different port and a separate unit; never the
  production binary path.
- Assume any worker with shell access may reach production. Scope the OS permissions, not just
  the prose.

After every worker run, before reporting success, verify the live install took no unplanned
change:

```bash
sha256sum /proc/$(systemctl show <unit> -p MainPID --value)/exe | cut -c1-16   # vs expected
systemctl show <unit> -p ActiveState --value                                  # must be active
sudo journalctl -u <unit> --since '-30 min' | grep -E 'cp .*bin/|shutdown signal|Deactivated'
```

A `cp …/target/release/<bin> → <install path>` line followed by `shutdown signal received` is
the signature of a lane deploying behind you. Restore from the rollback copy, restart, and
verify the served surface before telling the owner anything about the lane's results.

## A dead worker's uncommitted work is the first thing to rescue

A lane that runs for hours and dies with everything uncommitted has lost the work unless you bank
it, and the window closes the moment anything else touches the tree. Order of operations:

0. **First establish whether it is actually incomplete.** A worker killed by a provider error
   mid-pass often died *after* finishing its edits — the 402 or timeout lands on the report, not on
   the work. Read the tail of its log for how far it got, then run the compile and the suite before
   assuming partial. A tree that compiles clean and passes every suite is finished work that
   happened to be uncommitted, and labelling it "partial" sends a successor to redo it.
   - Log says it was still reading/designing → genuinely partial, follow the steps below.
   - Log says it was writing the report, or its last edits are already in the tree → verify, then
     commit as **completed**, not as a checkpoint.
   The commit message must state which it is, and why: "authorised recovery of work in flight" and
   "checkpoint, not accepted, N tests failing" are different claims that a future reader will act
   on differently.
1. `git status --short` and `git diff --stat` — establish what actually survived.
2. `cargo check -p <crate>` (or the language equivalent) — is it even coherent?
3. Run the crate's tests and **record the exact failing tests**. An interrupted implementation
   leaves its own feature failing; that is expected, not disqualifying.
4. Commit as a **checkpoint explicitly labelled not-accepted**, naming the failing tests and why,
   and push it to a branch so it exists off the machine.
5. Only then re-dispatch, telling the successor to *continue from the checkpoint*, not restart.

Do not quietly re-dispatch from zero: hours of worker context cannot be recovered, and a successor
that restarts re-derives the same half-design and may fail identically.

### A turn ceiling is not a completion, and the wave's real output is what survived

A lane can stop because it hit its budget, not because it finished — and the
two look identical in the transcript. Observed across sixteen lanes: every one
ended with `end status`, most had written code, **none had committed**, and the
whole wave's deliverable rested on the parent noticing before anything else
touched the tree.

So budget the *whole lane*, not the task: a lane needs turns for discovery,
editing, the compile cycle it is not allowed to run itself, and the commit. A
brief that spends the budget on a seven-defect scope delivers zero defects. One
defect per lane is the shape that survives a ceiling.

When a wave is cut off mid-flight, the parent's recovery order is fixed:

1. **Rescue uncommitted work first**, before diagnosing, before re-dispatching.
   `git status --porcelain` and `git diff --stat`; commit it labelled honestly
   ("preservation, not reviewed, not compiled" is a different claim from
   "complete"). One rescued wave carried ~1,900 lines of new code.
2. **Compile it.** Cross-lane contract disagreements only surface here.
3. **Fix the collisions yourself** rather than re-dispatching a wave at a tree
   that does not build.
4. **Then** re-dispatch only what genuinely did not land.

Re-dispatching onto a broken tree multiplies the merge problem by the lane
count — every new lane inherits a codebase no one has proven compiles.

A completed transcript (`final | end status=…`) proves the lane *stopped*, not that it
committed or wrote its report. So a finished wave is the moment to check three things in
this order, not to celebrate:

1. `git status --porcelain` — uncommitted work is at risk and outranks every report.
   **Commit and push it before anything else**, labelled honestly: "checkpoint, not
   accepted, not compiled" is a different claim from "completed".
2. `git rev-list --count <base>..HEAD` — commits actually banked.
3. Per-lane reports, as the weakest signal of the three.

**Put "commit before you finish" in the brief as a hard instruction**, not an
aspiration: *"If you are running low on turns, commit what works and report partial. An
uncommitted fix is worth zero; a committed partial is worth something."* Otherwise lanes
spend their last turns writing prose about work they never saved.

### Verify lane state from the tree before re-dispatching, never from reports

Re-dispatching a wave on the basis of missing reports wastes a full round: most of those
lanes did their work and simply never wrote the document. Build a **per-lane verified
state table by grepping the artefact**, one row per item, before spending a single
dispatch:

```bash
printf 'L17 skip-reason : '; grep -c 'CLICK' path/to/the/plan/File.java
printf 'L20 batch refs  : '; grep -c 'batch' path/to/UndoStack.java
printf 'L24 stale claim : '; grep -c 'glass blocks' docs/USAGE.md
```

A count of `0` where a fix should be, `2` where a stale claim should be removed, or a file
that exists but that nothing references, is the only evidence of state that survives a
lane dying before its report. Put those findings **into the successor brief as a state
table** — *"L18 DONE, L28 DONE, L19 PARTIAL, L17 NOT DONE"* — so re-dispatched lanes skip
finished work instead of redoing it, and so a partial lane is told to continue rather than
restart.

## A gate designed from symptoms does not catch the mechanism

Four "capability exists but never runs" defects looked like one class and were three:
a tool registered against a **null object** (`ClarifyTool::unconfigured()` — every call refuses
while the name is present), a module **exported and never called** (`window.ZeonSessions`), and
an enum with a runner and **no invoker** (`HookEvent`, zero production callers). A gate built on
"every registered tool has a production call site" passes on the first kind, because the
unconfigured sentinel *is* a call site. The gate has to assert the mechanism — "an open session
does not dispatch an unconfigured sentinel" — not the symptom's neighbour.

The same failure appeared in auth: a route whose guard **named the wrong identity** (a bearer
treated as a device, so the owner was refused a per-session grant) is not caught by a gate that
asserts "every route has a guard classification". The route had a guard, correctly applied.

Before proposing or accepting a gate:

- **Name the mechanism in one sentence**, then check the gate would fail on it. If you cannot
  state the sentence, the gate is an inventory of symptoms.
- **Count the mechanisms, not the instances.** Three instances of "broken while present" may be
  three different mechanisms needing three different assertions; one gate that catches the
  specimen is the trap.
- **Mutation-prove it before believing it**, every time: revert the fix, watch the gate go red,
  restore. A gate that passes on the unmodified tree has proven nothing at all. Neutering one
  assignment is usually enough to test a UI-honesty gate; expect several failures, not one.
- **Make sure the gate does not freeze the current structure.** A capability/route/pane-existence
  gate that fails when a route moves into a module or a client leaves `include_str` has encoded
  today's file layout as the release bar. Assert the property, not the path.

## Commit incrementally, or lose hours to one bad minute

Three lanes in one session reached ~970 combined tool calls with **zero commits** between them —
6+5+3 uncommitted files, the whole workstream resting on one process lifetime. Put it in every
brief as a standing instruction: bank each coherent step as its own commit, not one at the end.
The cost is trivial; the alternative is a provider hiccup erasing hours.

### Report commits, not activity — and intervene before the budget runs out

An instruction in the brief is not enforcement. Observed across four concurrent lanes in one
session: +1,742, +1,047, +437 and +2,603 lines written, **every lane at zero commits**, all four
stopping when their turn budget ran out. Nothing was lost only because the parent banked the work
by hand afterwards.

Two monitoring habits caused the miss, and both feel like diligence:

- **Watching CPU as liveness.** Three lanes sat at `0.0 %` CPU for eighteen minutes while
  genuinely working — a headless worker spends its time awaiting remote inference. Low CPU is
  neither progress nor a stall; see the session-activity diagnosis above before classifying.
- **Watching file counts as progress.** A dirty-file count climbing is *risk*, not delivery. It
  is the number that predicts how much is lost if the process dies.

So the status line you report, and the trigger you act on, is **commits**:

| Signal | Meaning | Action |
|---|---|---|
| commit count rising | real artifact banked | verify it, keep going |
| dirty climbing, commits flat | work at risk | **steer: "commit the coherent increment now"** |
| dirty high + near a turn/time ceiling | about to lose it | interrupt and require a commit |

Set the intervention threshold explicitly rather than watching a clock. A lane past ~15 dirty
files with zero commits is one provider hiccup from losing everything it has; a direct steer to
commit-and-continue costs one turn and converts unsalvageable work into reviewable work. Do not
wait for the run to end cleanly — these runs usually end on the budget, not on completion.

Corollary for a solo worker the same as for a wave: a monitoring loop that samples CPU, process
liveness, and dirty counts without ever checking `git rev-list --count <base>..HEAD` is not
monitoring. If the watcher never mentions commits, it is measuring the wrong thing.

## Lifecycle

1. Inspect live state and preserve unrelated dirty work. Trace the caller through the actual effect boundary before choosing file ownership; a configuration module alone may not own the operation that needs repair.
2. Pin scope, base/candidate identity, allow paths, toolchain, gates, and authorities. Include staged changes and hashes of allowlisted untracked source/tests; `git diff HEAD` alone omits new files. If a required effect module was excluded, preserve the old attempt and issue a successor scope instead of asking the worker to violate its allowlist.
3. Dispatch one bounded worker in the approved route and workspace.
4. Observe a real startup/API/tool event; a PID, spinner, empty log, or startup line is not progress evidence.
5. Quiesce each source writer before freezing its input; hash files while archiving and verify them again afterward, refusing a snapshot if the source changed. Include committed deltas and allowlisted untracked source/tests, exclude build trees and runtime fixtures, and bind each archive to its baseline and manifest. Integrate deltas against the common baseline rather than overlaying whole shared files. Snapshot creation alone does not establish a coherent candidate. Record candidate status and scoped hashes, and run parent-owned gates.
6. Read the diff and artifacts yourself; verify every claimed file and test.
7. Assign the independent verifier when the risk/profile requires it.
8. Record acceptance separately from effect authority.

## Quiet autonomous work

- When the owner goes offline, keep bounded work chunks and explicit continuations running under the authorized route; do not replace execution with repeated plans or status prose. Retain the full product scope while fixing the current defect.
- Prove one real tool-executing launch under the actual unattended environment before multiplying it. Keep client configuration, effective session policy, responding-model usage and source changes as separate observations.
- Keep monitoring local and quiet when routine notices are disabled. Track tool/test activity, tracked and untracked source changes, exit disposition and artifact completeness; a heartbeat or active wrapper alone is not productive work. Do not kill a live run solely because reasoning or compilation is quiet.
- Refill eligible slots with ready requirements when a worker returns; distinguish queued execution from active inference. Parse the structured result and unresolved implementation work before choosing the next action: exit zero with a partial report is not a completed task. Continue ordinary code, test and wiring repairs in the supported same lineage; escalate genuine provider, scope, safety or authority blockers without bypassing them.
- Pin shared entity schemas, persistence ownership, revision semantics and API payloads before launching dependent feature lanes; assign one storage/API steward. Isolated clones prevent file collisions, not incompatible implementations: independently invented stores and an unused generic library leave a serial integrator redesigning the system. Require each lane to name its real production consumer and exact shell mount contract.
- Scope feature lanes around executable user paths, not isolated libraries. Include implementation, actual CLI/UI/tool entrypoints, persistence and negative tests. Give shared registrations an explicit steward and require precise tested hook patches when workers cannot own those files; otherwise parallel workers drain into a serial integrator inheriting unfinished design. Before parallel writers start in a shared checkout, pin exact disjoint path allowlists, hash and preserve inherited dirty files, and designate the parent as the only integration and Git checkpoint owner. If a worker discovers it must edit another lane's path, return an exact blocked interface request; issue a successor scope after writers quiesce instead of silently broadening ownership.
- Compare tracked and untracked content against the dispatch snapshot before reporting new implementation. Tool activity may be discovery or scratch-only probing, so lead owner status with completed behavior, remaining gaps and current blockers, not API/tool counts. Distinguish prior-candidate passes, current-source passes, stale packages and deployed behavior.
- Reserve iteration budget for a regression, implementation, gate and final artifact. Prefer CLI-owned final-message capture when supported. If a result file is missing, retain the actual final event and patch as explicitly partial evidence; never manufacture a successful report from exit zero.
- Verify that repairs, integration, gates and review have real continuation triggers. A monitor that only records the initial workers is not an autonomous completion pipeline; name the stages that remain queued or require separate authority. Hand off through explicit component-ready/safe-checkpoint states, not a circular wait for an integrator to exit while it expects those same inputs. Prove writer quiescence before another actor mutates that root; frontend exit alone may not stop a durable backend run.
- Reuse a proven runner and validated test environment instead of creating another controller for every correction. Run focused gates while components change, then fresh full gates and packaging after convergence; any subsequent material source edit invalidates the affected evidence/artifact bindings. When a full run exposes concrete failures, repair and rerun those exact tests before launching another full run; repeated whole-workspace runs with known failures consume time without increasing coverage.
- Reconcile a returned candidate against the original requirement ledger before closing the workstream. A clean commit, passing focused harness or worker's narrowed report cannot substitute for the requested main route, working executor or full backend workflow. Preserve the pin, return ordinary implementation gaps to the same supported lineage, and distinguish true authority blockers from unimplemented source work; source-only restricts live effects, not every implementation of execution logic. Escalate genuine security/scope changes through the applicable procedure rather than silently broadening authority.
- Keep failing required gates failing until repaired or explicitly dispositioned by the parent under the applicable acceptance contract. Baseline reproduction establishes provenance, not a waiver: inherited failures affecting an advertised workflow remain product gaps. Record any proposed narrowing separately; do not replace full-workspace gates with touched-crate checks and report the original contract satisfied.
- On an owner-directed model switch, inventory active workers and queued/dependency-triggered consumers, preserve source and checkpoints, retire the exact obsolete producers before replacements write, and verify the new provider/model/reasoning with actual execution metadata. Keep unrelated workers and the separately assigned reviewer unchanged; carry source-bound handoffs rather than pretending a cross-provider request is a same-session resume. If the gateway rejects provider/model overrides on resume because launch policy is frozen, launch a fresh session WITHOUT `--resume` using the authorized `--provider`, `-m`, `--reasoning` and `--in` values, pointing at the preserved quiescent candidate and a compact handoff. Verify an actual tool event and source milestone before calling the successor productive; a marker-only route probe proves neither continuation support nor implementation.

## When the owner says "finish it yourself", the parent becomes the only lane

An honest "nothing landed" report is the right first move and it is not the deliverable. Once the
owner says *finish it yourself*, **stop all children before the first edit** — a lane still running
against the tree you are about to edit is a second writer on one checkout, and its eventual commit
will either conflict or silently swallow your work.

### Prefer a handoff to a kill when the lane is still productive

"Stop the delegation" does not mean "kill it now". A child interrupted mid-edit can leave an
uncommitted tree that is partially coherent, and re-deriving its analysis costs the whole
discovery pass. When the owner asks you to take over — or when you decide to — steer it to a
clean stop instead, and only kill a lane that ignores that:

```text
WIND DOWN NOW — this is being handed to the parent. Do NOT start new work.
1. Finish only the atomic step you are in, then commit and PUSH the branch.
   Compiling-but-incomplete is acceptable; a broken uncommitted tree is not.
   If tests do not pass, name the failing tests — do not claim green.
2. Do NOT merge, deploy, or open a PR.
3. Do NOT clean up or delete your worktree — the parent reads it.
Then report: BRANCH + pushed sha, DONE+VERIFIED (test names, counts), REMAINING
(files, functions, line areas, enough to continue without re-deriving),
DECISIONS that constrain the finish (env vars, endpoints, shapes), and
UNVERIFIED/RISKS. Be specific and honest about what is not done.
```

Two properties make this work: the **pushed sha** gives you a real artifact to verify instead
of a self-report, and the **DECISIONS** field is what stops the parent from finishing the work
against a different contract than the child built to (a different env var name, JSON shape, or
route meaning). Ask for the decisions explicitly — a child will not volunteer the assumptions it
made without noticing them.

Then verify the handoff rather than trusting it: `git log -1 origin/<branch>`, re-run the suite
in a clean worktree of that branch, and read the code yourself. A handoff summary is a claim
about the branch; the branch is the evidence.

- `delegate_task(action='stop', subagent_id=…)` returns `interrupt_requested`, not stopped. Verify
  by listing and by checking that the tree is not still moving; a partial result still arrives
  later as a completion message, so do not wait for it before starting — just do not let it write.
- **Preserve its uncommitted tree as the starting point, not as the plan.** Read `git status` and
  the diff, decide what is salvageable, and continue from there. Discarding a stalled lane's edits
  to "start clean" throws away the only work that exists.
- **Do the work in vertical slices that each end in a commit**, and run the real gate after each
  slice. This is the same slice order as the partial-port recovery above; what changes is who
  executes it.
- Report commits and executable counts, never a new estimate. If the owner asks how long, answer in
  remaining work units and blockers; a fabricated wall-clock number after a stalled delegation is
  the least useful sentence available.

## A stalled lane's own report is where to find what it actually produced

Before declaring a delegation round empty, read the live transcripts rather than the liveness
list. A lane reported as failed may have completed real work that died on the *report* step:

```bash
grep -E 'final \| end status=' <live_transcript>       # how the lane actually ended
```

Two shapes both look identical in a status poll and mean opposite things: `status=failed` after the
edits landed (work is in `git status`, rescue it) versus `status=failed` mid-research (genuinely
partial). The `end status` line plus a write count settles it in one read — see the dead-worker
rescue order above.

Also distinguish *research completed* from *nothing done*. A lane that extracted the exact upstream
source for 48 handlers and then hit a provider limit produced an asset worth keeping: the scratch
tree it built is often the cheapest input the successor gets. Say which it is explicitly — "one
research lane gathered usable context; no implementation" — instead of folding it into a flat
"nothing landed".

## Never credit a model that did not run — check the header, then say so

When the owner asks "did you use <model>?", the answer comes from the completion header, not from
the dispatch arguments. On the bundled backend a `model=`/`provider=` argument is accepted and
discarded (see below), so a lane the parent described as "the Luna pass" may have run on an
entirely different provider — and one session's lanes were reported as Luna while every child ran
the inherited default.

- Read the `Role: leaf   Model: <id>` header and compare it to what you claimed.
- If they disagree, **say which model actually ran, why, and correct the earlier claim.**
- Re-dispatch pinned at the launcher if the model matters; do not re-assert the pin.

Attributing work to a model that never executed it is a false evidence claim even when the output
is fine, and it corrupts every downstream cost and routing conclusion.

### Two CLI-invocation traps that fail before any model runs

Both cost a full dispatch and look like "the model produced nothing".

- **Mutually exclusive flags exit 2 instantly.** `codex exec -s workspace-write --approve-for-me`
is rejected (`--sandbox cannot be used with --approve-for-me`), exit code **2**, empty output file.
  Poll the session and read `output_preview` before concluding a model failure — a 2 is a usage
  error. Check `--help` for the flag combination rather than adding flags until it works.
- **A worker with a read-only sandbox cannot commit.** In a linked git worktree the shared metadata
  (`../.git/worktrees/<name>/index.lock`) is outside the writable root, so `git add/commit` fails
  with `Read-only file system` and the lane ends with complete tree + no commit. Either run the
  lane with a writable worktree root, or expect to bank the commit as the parent — and state which
  in the report rather than calling the lane incomplete.

## Mid-run scope redirects: preserve the worker lineage

When the owner broadens or redirects an active implementation, treat the redirect as a successor instruction to the SAME worker, not as a reason to restart or silently broaden the candidate.

1. Record the new scope, protected invariants, allowed paths, gates, and forbidden effects in a delta brief.
2. Queue or resume the exact active session/thread so the implementation lineage, inspected context, and in-progress edits survive.
3. Capture the exact session UUID and queued-message identifier. A queue acknowledgement proves admission only, not consumption.
4. Verify consumption from the live transcript or a unique redirect marker before reporting the redirect as delivered. If the active turn has already ended, resume the exact thread with the delta brief; do not create a fresh worker unless the owner asks for one.
5. Re-read the worktree after queuing. Preserve the worker's existing dirty edits; do not reset, stash, or overwrite them. Distinguish those inherited edits from the redirect's new work in the candidate evidence.
6. Material scope expansion invalidates the original candidate pin and completion gates. Require a fresh full gate set and independent review against the final exact candidate.

Do not report "redirect applied" from the queue response alone; that is transport evidence, not execution evidence.

## An honest "not done" is not progress — convert it into parent work

Reporting a stalled lane truthfully is necessary and still insufficient. The owner's
next question after "still progressing?" is almost always "then do it yourself." When a
lane's `end status` shows it stopped, or three polls show the same commit count, the
correct move is to **take the work into the parent in the same turn** — not to publish
another status line and wait.

- **Diagnose, then act.** Read the lane's `final | end status=` line and its write count.
  Provider `429`/`404` means the lane is dead, not slow: stop dispatching to that route
  and pick up its uncommitted tree. For a linked worktree that is the normal end state —
  the worker cannot commit, so its edits are sitting in `git status` waiting for you.
- **Every status reply names a commit count and a next action**, never a restatement of
  the same lane list. `git rev-list --count <base>..HEAD` ascending is the only progress
  signal; a reply without it is a narration.
- **Do not answer "how much longer?" with a wall-clock estimate you cannot back.** Give
  the remaining *work units* (tools, families, tests) and the blocker that makes them
  slow, or say the estimate is multi-session. A fabricated "2-4 hours" on research that
  has produced no commits is the least useful sentence in the conversation.
- **When the owner says "finish it yourself", drop all lanes immediately.** Stop or let
  quiesce the running children first, then work the tree directly. Continuing to poll
  children you have replaced is the most expensive form of waiting.

## Implementation order when a partial port must be finished

A port stalled mid-way is finished in **vertical slices that each end in a commit**, not
by resuming the broad research pass that stalled. Slice order that survives:

1. **The contract table first, as data.** Re-extract the full `(name, method, path,
   query, body, schema)` set mechanically from the upstream package, write it as a data
   module with tests proving counts, that every path marker is a declared argument, and
   that no read is a non-`GET`. This makes the remaining surface self-describing.
2. **The dispatcher that owns no fallback.** Every special-case body is a named `Body::`
   variant so a missing implementation is a compile error, never a defaulted `POST`.
3. **A strict local mock, then assert on the wire.** Record every request in the mock and
   assert exact method/path/query/body — including that routing keys such as a panel slug
   never appear in a body. This is the gate that catches the wrong-verb class.
4. **Only then the bespoke handlers**, in families, each family's shared machinery written
   once before its individual tools.

## Verified procedure learning

For any non-trivial workflow that succeeds, the orchestrator MUST check whether the exact working commands, tool names, flags, namespaces, routes, or gates should be preserved in a skill/reference. If reusable, create or patch the smallest relevant skill using `verified-command-procedures`. Record only live-verified syntax and authoritative read-back evidence; label failed, stale, or unverified alternatives instead of publishing them. This applies across all domains, not only Minecraft or Pterodactyl.

| Invocation | Reference |
|---|---|
| Claude Code | `references/cli/claude-code.md` |
| Codex Terra/Luna/Sol | `references/cli/codex.md` |
| GrokBuild | `references/cli/grok-build.md` |
| OpenCode | `references/cli/opencode.md` |
| Packet schema | `references/contracts/packet-contracts.md` |
| Fan-out mechanics: model-id probes, two-wave dispatch, slot↔lane mapping, write/commit monitoring, truncation, kill-by-PID | `references/delegation-mechanics.md` |

### Agent Delegation — compact reference map

`agent-delegation` is the common delegation layer. Load only the branch needed for the current packet.

## Load order

1. `agent-delegation` — common contract, lifecycle, cache discipline, parent-owned verification.
2. `evidence-gated-agent-orchestration` — risk, pins, acceptance, independent evidence, and effect authority when the task is consequential.
3. `hermes-model-routing` — model/provider/sensitivity/role routing.
4. One branch reference below — only when that mechanism is actually invoked.

## Branch map

| Branch | Reference |
|---|---|
| Briefs, result packets, reviewer handoffs | `contracts/packet-contracts.md` |
| Generic external worker lifecycle, worktrees, resume, root/sandbox pitfalls | `cli/external-worker-lifecycle.md` |
| Claude Code | `cli/claude-code.md` |
| Codex / Terra / Luna / Sol | `cli/codex.md` |
| SuperGrok / GrokBuild | `cli/grok-build.md` |
| OpenCode | `cli/opencode.md` |
| Warm sessions, cache, background notifications | `operations/cache-and-lifecycle.md` |
| Explicit `$ultracode` / tournament / swarm boundaries | `operations/ultracode-boundaries.md` |

## Intentionally separate

- `evidence-gated-agent-orchestration` remains the safety and acceptance authority.
- `hermes-model-routing` remains the route and model authority.
- `delegating-parallel-builds` remains the large-wave development runbook.
- `ultracode` remains the explicit workflow/packet artifact runbook.
- Project skills remain project-specific; do not load them as delegation prerequisites unless the task enters that project.

## Legacy names

`delegation-prompt-engineering`, `delegating-to-cli-coding-agents`, and provider skills remain discoverable for compatibility. They point to this layer; ordinary dispatch should load this umbrella plus one selected reference instead of loading the historical full runbook.

### Claude Code reference

Load this only when invoking Claude Code. The common worker contract remains in `agent-delegation`; risk and model choice remain in the canonical skills.

## Role and route

Use Claude Code primarily for UI/frontend and complex multi-file UI refactors. For protected/correctness-critical work, route through the approved Routera path and preserve the required state/verification roles. Do not use prompt text to impersonate another model.

## Preflight

```bash
claude --version
claude --help
claude -p 'Reply with exactly: AUTH_OK' --max-turns 1 --output-format json
```

A real print-mode probe is stronger evidence than `auth status` alone. Inspect only credential names/presence; never print values. On this host's Routera Claude Code route, use the existing mode-0600 env file without reading it into the transcript, set `ANTHROPIC_BASE_URL` to the Routera host without a trailing `/v1`, and use the exact configured model ID. Do not duplicate keys into prompts or logs.

For a local npm installation, install into a dedicated prefix and verify the actual executable with `"$PREFIX/node_modules/.bin/claude" --version`. If npm reports the package's postinstall was blocked by its script-approval policy, run that package's documented installer explicitly (for `@anthropic-ai/claude-code`: `node "$PREFIX/node_modules/@anthropic-ai/claude-code/install.cjs"`), then re-run `--version`; package presence alone does not prove its native CLI binary was installed.

When the owner requires prompt caching, prove it from Claude Code's JSON usage, not latency or configuration: run two requests with the exact same model and unchanged system/tools/context prefix, then inspect `usage.cache_creation_input_tokens`, `usage.cache_read_input_tokens`, and the per-model cache counts. A positive creation count on the warm-up and a positive read count on the repeat prove the path; zero counts mean caching is unproven, even if both requests succeeded. Keep the cacheable prefix above the selected model/provider's minimum and avoid changing the prefix between calls.

## When print mode hangs with zero output, probe the endpoint before blaming the CLI

`claude -p …` returning nothing until timeout has three very different causes, and guessing
between them wastes an hour: a first-run prompt waiting on stdin, an auth/route failure, or a
**provider-side plan/quota limit**. Distinguish them by bypassing the CLI entirely and hitting
the messages endpoint the launcher configured:

```bash
T=$(python3 -c "import yaml;print(yaml.safe_load(open('<hermes config>'))['providers']['<prov>']['api_key'])")
BASE=$(python3 -c "import yaml;b=yaml.safe_load(open('<hermes config>'))['providers']['<prov>']['api'];b=b.rstrip('/');print(b[:-3] if b.endswith('/v1') else b)")
curl -s -D /tmp/h.txt -X POST "$BASE/v1/messages" \
  -H "x-api-key: $T" -H "anthropic-version: 2023-06-01" -H "content-type: application/json" \
  -d '{"model":"<model>","max_tokens":8,"messages":[{"role":"user","content":"hi"}]}' -o /tmp/b.json
grep -iE '^HTTP|retry-after|x-ratelimit' /tmp/h.txt; head -c 400 /tmp/b.json
```

A `429` carrying a plan-limit body and a `retry-after` is **provider exhaustion, not a broken
CLI and not a bad flag** — report the limit, the window and the reset time, and stop. A `404`
with `{"detail":"Not Found"}` usually means the base URL is doubled: Anthropic clients append
`/v1/messages` themselves, so a configured api ending in `/v1` must have that segment stripped
before export. Never conclude "Claude Code is broken" from a hang without this probe.

## Multi-provider launcher: one script, route as an argument

When the same CLI must serve two providers, do not duplicate wrappers with embedded keys. Use
one launcher that takes the route as its first argument, reads the credential out of the Hermes
provider config at launch, and `exec`s the binary with it exported to the child only:

```bash
# claude-route <g0i|routera> [claude args...]
export ANTHROPIC_BASE_URL="$BASE_URL"          # no trailing /v1
 export ANTHROPIC_AUTH_TOKEN="$API_KEY"
export ANTHROPIC_API_KEY="$API_KEY"            # set both: builds differ in which they read
```

Run the model/provider family preflight first and refuse on mismatch — a Claude model on a
`codex_responses` provider still answers but silently loses prompt caching. Keep the two
provider configs as separate inert entries and never invoke a provider the owner has not
authorized for the task.

## Bounded invocation

```bash
claude -p "$(< /absolute/repo/.workflow/task.md)" \
  --model <approved-id> \
  --effort max \
  --max-turns <N> \
  --allowedTools 'Read,Edit,Write,Bash' \
  --output-format json
```

### `--effort` is not optional when quality matters

The CLI exposes `--effort <level>` with `low|medium|high|xhigh|max`, and **the default is not
max**. Omitting it silently halves the reasoning depth of a run that looks identical in the
process table — same flags, same model, same duration — so a brief demanding careful audit work
gets whatever the default is and nobody notices. Always pass it explicitly:

```bash
claude --help | grep -A2 -- '--effort'
```

Wrap the whole invocation instead of re-typing flags. A missed flag is unobservable; a wrapper
that hardcodes it is not forgettable:

```bash
# cc-worker --brief brief.md --workdir /tree [--resume <sid>]
cc-worker() {
  claude-route <provider> --model <model> \
    --effort "${EFFORT:-max}" --max-turns "${TURNS:-150}" \
    --max-budget-usd "${BUDGET:-10}" \
    --permission-mode bypassPermissions \
    --allowedTools 'Read,Edit,Write,Bash,Grep,Glob' \
    --output-format json "$@"
}
```

### `--max-budget-usd` counts the WHOLE SESSION, not the invocation

The cap compares against cumulative session cost. Resuming a session that already cost `$2.64`
with `--max-budget-usd 1.50` aborts on the **first turn** with `subtype: error_max_budget_usd` —
which reads like a model failure and is actually a mis-sized cap. Size it from the resume's
reported total plus the room you want, or leave it generous while the account has headroom.

Two further traps when reading its output:

- **The figure is list price, not your bill.** A gateway/reseller can bill a fraction of the
  CLI's `total_cost_usd` (measured once at ~6.9x). Size caps from the provider's own `/v1/usage`.
- **A killed run writes no result block.** `--output-format json` emits only at exit, so a
  SIGTERM'd run leaves a zero-byte file. Read `~/.claude/projects/<slug>/<session>.jsonl` for
  live usage; sum it across resumes because `--resume` appends to the same file.

`<synthetic>` model entries in that transcript carry zero tokens and mark locally-generated
entries — filter them before concluding the model changed.

### Resume to raise effort, and make the successor audit its own draft

A default-effort run cannot be upgraded in place: kill it and `--resume` the same session id
with `--effort max`. Because the session context survives, the successor does not re-read the
repo, and the first instruction should be to **re-verify what the previous invocation already
wrote** rather than continue forward:

```text
1. git diff — read every hunk you already wrote and judge it again at this effort.
2. Check for half-applied edits: an interrupted process leaves unbalanced braces,
   orphaned references and duplicated blocks. node --check / cargo check first.
3. For every gate added: revert the fix, show the suite FAILS, restore, show it PASSES.
   A gate that passes both ways is not a gate — delete it or report you could not write one.
4. Revert anything you cannot justify; a smaller correct diff beats a larger unverified one.
```

That last point matters more than it looks: in one codebase three separate suites asserted a
*shape* instead of exercising the *path*, and each passed while shipping a broken feature.

Use `Read` only for a review. Under root, do not use permission-bypass flags; grant a granular allowlist. Do not ask the worker to commit, push, deploy, publish, restart services, alter credentials, or enable billing unless a separate authority explicitly covers that effect.

## Continuation

Capture `session_id` from JSON and prefer:

```bash
claude -p "Delta brief: reconfirm live state; prior self-report untrusted. <remaining gate>" \
  --resume <session-id> --max-turns <N> --output-format json
```

Use `--continue` only for the most recent same-directory lineage. Re-pin on scope/risk/candidate changes.

## Verification

Parent checks `git status --short`, `git diff --stat`, exact diff scope, artifacts, and tests/builds independently. `error_max_turns`, empty result, or exit 0 with no diff is not completion; preserve the partial candidate and use the lifecycle reference.

### Codex reference

Load this only when invoking Codex. `codex` is the CLI-specific safeguard; `agent-delegation` owns the shared worker contract, while `hermes-model-routing` chooses Terra, Luna, or an explicitly authorized Sol lane.

## Roles

- Terra: preferred independent read-only verification for eligible candidates and bounded typed work after live route proof.
- Luna: correctness-critical, billing, control-plane, auth/RLS, migration, and concurrency implementation.
- Sol: independent read-only verification by default. An explicit owner instruction may authorize Sol implementation as a role exception; the worker still returns a candidate only and cannot accept, deploy, publish, or authorize effects. Record the exception in the dispatch packet and require independent review of the resulting candidate.

Never use `delegate_task`, `sol chat`, a Hermes Sol profile, or prompt role-play as a substitute for actual Codex.

## Owner-requested installation

1. Inspect `command -v codex`, the existing client's `--version`/help, and nonsecret config metadata before installing; preserve unrelated binaries, aliases and user configuration.
2. When installation is authorized, resolve the official package with `terminal(command="npm view @openai/codex@latest version dist.integrity dist.tarball repository.url --json --registry=https://registry.npmjs.org", timeout=60)`. Pin the returned version/integrity rather than using a mutable latest tag for the installation.
3. Install into the approved user-owned prefix with `terminal(command="npm install --prefix <approved-prefix> --ignore-scripts --no-audit --no-fund --save-exact @openai/codex@<pinned-version> --registry=https://registry.npmjs.org", timeout=180)`, using authorized detached execution if it must outlive the turn. Check package-lock integrity and execute the installed CLI's absolute `--version` path; package download alone is not installation proof.
4. Keep custom-provider setup nonsecret and scoped. Preserve existing default configuration; use an explicit dedicated config home when the packet requires isolation. Use approved credential references, not plaintext key copies. Verify help and run the tool/transport preflight below before dispatch.

## Fresh-session/default-provider parity

If the owner reports that a fresh session works by running plain `codex`, reproduce that exact behavior first:

```bash
codex --version
codex exec --help
codex
```

For automated work, start with `codex exec` and omit `-c model_provider=...`. Read the startup header and record the actual Codex version, model, provider, sandbox, and reasoning effort before adding any explicit alias. Do not diagnose balance or entitlement until this default route and current client version have been tested.

## Verified default Routera Terra invocation

The verified VonixGuardian route on 2026-08-26 used Codex `0.149.1`, default provider `routera`, and prompt-contained JSON:

```bash
codex exec \
  -m openai/gpt-5.6-terra \
  -c model_reasoning_effort=xhigh \
  -s read-only \
  --skip-git-repo-check \
  --ephemeral \
  -C /absolute/candidate \
  -o /absolute/verdict.json \
  - < /absolute/review-brief.md > /absolute/review.log 2>&1
```

Use `-o` as the tested parent-owned final-message capture. Put the complete JSON contract in the prompt and validate it parent-side. Do not add `--output-schema` to a substantive Routera request by default; prove schema enforcement with a bounded same-route probe first.

Expected header:

```text
model: openai/gpt-5.6-terra
provider: routera
sandbox: read-only
reasoning effort: xhigh
```

The successful recipe had no explicit `model_provider` override. An explicit provider selector is a separately recorded fallback, not the first step when default Codex works.

## Responses and cache preflight

1. Recheck `terminal(command="codex --version; codex exec --help", timeout=20)` before choosing flags. For an owner-authorized custom provider using environment-key auth, inspect only nonsecret provider metadata and explicitly set its supported `wire_api = "responses"`; reference the approved environment key, never copy its value into config or argv. Preserve default-provider parity unless the packet explicitly selects a custom route.
2. Use a disposable synthetic workspace and the same installed binary, provider, model and reasoning selection intended for real work. Run a small `codex exec` assignment that creates a harmless source file, executes it and returns a fixed marker. Capture JSON events and use `-o` for the parent-owned final message; do not give the worker that same output path.
3. Verify the emitted endpoint through an approved loopback capture or sanitized request trace. Record method, path, requested model and response status only; never log authorization, bodies or protected prompts. A live `/responses` request plus a successful tool execution is stronger evidence than a config value or banner. Keep any capture forwarder restricted to the pinned approved destination and synthetic probe.
4. Read the generated source and actual command result, validate the final marker and inspect the client's raw usage schema. Record cached input separately from fresh input without adding a cached subset twice. A successful Codex route proves that route only; it does not repair another client's constructor or establish a historical billing cause.

## Provider/model rules

- Preserve the exact model ID proven by the selected provider. The default Routera Terra route above uses `openai/gpt-5.6-terra`.
- For an explicitly selected `g0i_codex` route, use its configured bare model ID such as `gpt-5.6-terra`; do not prepend `openai/` unless a live probe proves that form.
- Provider aliases are Codex-client-local. Inspect live help and the startup banner; do not copy an alias from Hermes configuration without proof.
- Never print, hardcode, log, or place credential values in prompts. Use only the configured auth/environment path.

## Resume

```bash
codex -C /absolute/repo -s workspace-write exec resume --last -m openai/gpt-5.6-<role> "Delta brief: ..."
```

Resume only same-lineage work after verifying the current `codex --help` and `codex exec resume --help` flags. Retain the exact candidate pin, workspace, model, route, and sandbox boundary. Issue a successor pin after material changes.

Codex CLI options are not uniformly accepted across subcommands. Global options such as `-C`, `-s`, and `--add-dir` belong BEFORE `exec resume`; `exec resume` may reject them when placed after the subcommand. Conversely, options documented only by `exec resume` must remain after it. Use the live help output as the authority rather than copying flags between `exec` and `exec resume`.

Verified resume shape on Codex 0.172:

```bash
codex -C /absolute/repo -s workspace-write \
  -c sandbox_workspace_write.network_access=false \
  exec resume <exact-session-uuid> -m gpt-6.2-sol -o /absolute/final.txt - \
  < /absolute/delta-brief.txt
```

Explicitly re-bind the exact owned output and scratch directories with global `--add-dir`; successful thread resume does not prove old additional write roots survived. A resumed worker may otherwise finish tests but be unable to write its original RESULT.json. Prove a real write in the scoped directory, never grant an entire credential-bearing home as a workaround.

`codex queue --thread <exact-uuid> --message <text>` is a verified native queued-message operation on this client. A returned queue identifier proves admission only, not consumption by an active turn; verify the resulting execution before reporting a live steer as delivered.

For a mid-run scope expansion or redirect, queue the delta to the exact active thread so the same implementation lineage and dirty edits survive. Include a unique marker in the delta, then verify that marker appears in the live transcript before claiming consumption. Re-read `git status` and the candidate identity after queuing because the worker may already have modified the tree. If the turn ended before consuming the queue, resume the exact thread with the delta rather than starting a fresh worker. Treat the broadened scope as a successor candidate: rerun the full gate set and obtain fresh independent review against the final exact commit/tree.

When the owner broadens a delegated scope, write the replacement brief as an explicit supersession of the earlier narrow scope. Enumerate the newly included product areas, require the worker to continue existing dirty edits, and name prior open issues to address. Do not let the original bounded brief remain the operative scope merely because the worker started under it.

## Codex-specific gates

- Inspect `codex exec --help` before relying on flags; CLI versions can change the accepted syntax.
- Use a unique output file and transcript per attempt.
- Do not ask Codex to write the same artifact path captured by `-o`; `-o` writes the final message.
- Treat exit status, a marker, and final prose as self-report until the parent reads and validates the exact output file.
- Parent reruns deterministic gates. Independent verifiers use read-only execution, exact candidate identity, `mutations_made:false`, and separate Hermes acceptance/effect authority.

## Detached CLI lifecycle

- Do not rely on `terminal(background=True, persist_on_release=True)` to survive a `gateway_turn_interrupt`; that interrupt can terminate the process tree. For an owner-authorized durable run, use a detached user service and retain its unit name, PID, exact argv, pin, transcript and final-message paths.
- Verify the selected service environment before inference. A user manager need not inherit the shell's Python, Node or Cargo paths. Run the installed CLI's absolute `--version` path there first. Use the verified Python interpreter, an explicit nonsecret PATH, and optionally the package's installed native Codex binary; do not install missing dependencies into active Hermes merely to repair a launcher.
- A verified launch shape is `terminal(command="systemd-run --user --collect --unit=<unique-owned-unit> --property=Type=exec --property=Restart=no --property=StandardOutput=append:<owned-log> --property=StandardError=append:<owned-log> <verified-python> -I -B <pinned-runner> <lane>", timeout=30)`. Resolve all placeholders from the current packet. Read back with `systemctl --user show <unit> --property=ActiveState,MainPID,ExecMainStatus --no-pager`, then inspect the actual CLI transcript and child PID. A live wrapper is not evidence that inference or coding started.
- Preserve interrupted attempts. Before retrying, prove the old wrapper/client are dead, the lease is free, the candidate and inherited dirty patches match the pin, and no sibling owns the same paths. Use a new attempt directory. A pre-client interpreter/PATH failure is not a provider or entitlement diagnosis.
- When sandboxed builds use per-attempt scratch/Cargo paths, include those exact directories in the writable allowlist. Use isolated cache metadata and read-only dependency-cache references rather than granting writes to an entire credential-bearing home directory.
- Record the child CLI exit code and tool/file-change evidence separately from the wrapper/service exit. Do not accept a zero-exit supervisor after a failed client. Clean up only exact owned failed units; do not restart production services or unrelated jobs.

### External worker lifecycle

Provider-specific commands belong in the selected CLI reference. These rules are provider-neutral.

## Dispatch

1. Inspect the live repo and preserve unrelated changes.
2. Pin base/candidate identity, worktree, ownership, forbidden paths, gates, and effect authorities.
3. Prefer a headless/stdio mode for bounded automation. Verify the installed CLI help before choosing flags.
4. Use an isolated parent-created worktree when automatic worktree creation is not observably materialized.
5. Do not pass credential values in prompts or logs. Root-safe granular permissions beat bypass flags when the CLI refuses bypass under root.

## Liveness

A live PID is not proof of progress. Confirm a real provider/API/tool event at startup, then use the completion notification for bounded background work. Do not poll-loop a notify-enabled process. If the process exits, waits for approval, loses auth, or has stale activity, classify the packet as blocked/failed and preserve the partial tree.

## Completion order

```text
worker quiescent
  → record HEAD/status/scoped hashes
  → read actual log and result packet
  → rerun parent gates
  → independent verification if required
```

Exit 0, startup text, spinner state, an empty diff, or a worker summary is not completion evidence.

## Resume

Resume the same session only when repo, worktree, role, risk, scope, and pin remain valid. Store session ID, worktree, model/provider, and pin digest without secrets. The successor prompt is delta-only and says: reconfirm live state; prior self-report is untrusted. Issue a successor pin on any material scope, risk, or candidate change.

A high-reasoning turn-cap failure is a packet-gate failure. Preserve the partial candidate, resume once with the missing packet/gate, then stop repeated cap retries and invoke the required verifier.

## Parent verification

Run tests/builds independently. Inspect tracked and untracked files, frontmatter/config parsing, scope, secret-shaped residue, activation/registration seams, and forbidden effects. If HEAD or owned paths change during verification, invalidate all evidence and start again at the candidate pin.

## Migration separation

Application implementation workers do not perform SSH, DNS, storage migration, credentials, production cutover, service restart, deletion, or decommission work. Those effects require a later risk-classified lineage and separately pinned authority.

### GrokBuild reference

Load this only for the authenticated SuperGrok/Grok Build CLI route. The live default exact model is `grok-4.6`; never invent a model ID. Never use Grok Build as the Hermes face, sole R3/R4 owner, or sole verifier.

## Allowed lane

Use for all main non-sensitive substantive R0-R2 builds plus nearly all eligible non-sensitive substantive planning, review, research, UI/frontend, scoped reversible code, and high-volume iteration after Luna's fresh route-proof gate. Very small, low-risk, clearly scoped edits with an obvious deterministic check stay in Hermes for Luna to perform directly. Grok is the primary worker for substantive eligible work in this lane. Grok receives only non-sensitive data or sanitized non-sensitive packets, unconditionally. R3/R4, protected content, security classification, billing/control-plane, production, external writes, and arbitration escalate before dispatch.

## Mandatory live preflight

```bash
grok --version
grok models
timeout 45 grok -p "Reply with exactly: GROK_AUTH_OK" -m grok-4.6 \
  --reasoning-effort high --cwd /tmp --output-format plain --max-turns 1 --no-subagents \
  --no-plan --permission-mode plan --disable-web-search
grok --help
```

Pin the exact ID returned by `grok models`; never invent `grok-build`. The subscription-backed SuperGrok login and bounded probe are the authority. Use only flags present in the live help. Current verified CLI: `grok 1.0.5`; older recipes are historical and must not override live help.

## Headless dispatch

```bash
grok --prompt-file /absolute/repo/.workflow/task.md \
  -m grok-4.6 --reasoning-effort high --cwd /absolute/repo --always-approve \
  --max-turns 100 --disallowed-tools Agent --output-format plain \
  > /persistent/path/worker.log 2>&1
```

Use `--reasoning-effort medium` only for bounded mechanical/static lanes. Omit `--disallowed-tools Agent` only for explicitly approved native disjoint fan-out; the parent remains responsible for integration and gates.

Launch as a Hermes background process with completion notification, not shell `nohup`/trailing `&`. Prefer `--continue`/`--resume` for same-lineage repairs. There is no direct Routera/G0I Grok fallback under this policy. If the authenticated SuperGrok route is unavailable or the fresh route-proof probe fails, use same-contract Luna/native delegation or stop and report the failure; never silently change the owner-facing model or send protected data.

## Same-chat accounting and verification

For charge investigations, test multiple messages in one session—not separate one-turn sessions:

```bash
grok -p "..." -m grok-4.6 --cwd /tmp --output-format json --max-turns 1 ...
grok --resume <same-session-id> -m grok-4.6 --cwd /tmp --output-format json --max-turns 1 ...
```

Capture `sessionId`, `requestId`, `usage`, `modelUsage`, `total_cost_usd`, and `total_tokens` for every turn. In the verified 2026-08-08 subscription test, all three turns reused one session; turn 2 reported `input_tokens=5426`, `cache_read_input_tokens=6528`, `output_tokens=27`, `total_tokens=11981`, and `costUSD=0.0129724`. The total is the sum of input + cache-read + output; the lower cost demonstrates cache pricing, not duplicate fresh-input billing. Raw prompt size alone is not proof of billing.

After quiescence, record candidate HEAD/status, read the actual log, inspect the diff, rerun tests/build/runtime gates, and reject empty/no-op or parse-failure runs. Worker PASS is not acceptance.

### OpenCode reference

Load this only when the user explicitly selects OpenCode or the approved workflow calls for it. The common packet, safety, and verification contract remains in `agent-delegation`.

## Preflight

```bash
which -a opencode
opencode --version
opencode auth list
opencode --help
```

Use the binary and provider actually resolved by the live environment. Do not print credential values.

## Bounded work

```bash
opencode run "$(< /absolute/repo/.workflow/task.md)" --format json
```

Use `-f` only for explicitly scoped files. For interactive iteration, use a PTY/background session; exit with Ctrl+C or process termination, never `/exit`. Keep one repository/worktree per session and do not share a write tree with another worker.

## Continuation and verification

Use `-c` or `-s <session-id>` only when the same repo, role, scope, and pin remain valid. Parent reads the actual result, checks changed paths/diff, reruns gates, and treats a worker summary as self-report. OpenCode has no authority to accept, deploy, publish, message, destroy, alter credentials, or enable billing.

### Delegation packet contracts

Use these shapes with `agent-delegation`. Keep the full contract in a workflow artifact when the task is R3/R4, cross-surface, or likely to outlive the current turn.

## Worker packet

```json
{
  "status": "candidate_complete|blocked|needs_escalation|failed",
  "ticket_id": "...",
  "pin_digest": "sha256:...",
  "candidate_digest": "sha256:...",
  "role": "implementer|researcher",
  "mechanism": "hermes_child|claude_code|codex|grok_build|opencode",
  "changed_files": [],
  "requirements": [
    {"id": "R1", "disposition": "satisfied|unsatisfied|unknown", "evidence_ids": []}
  ],
  "evidence": [
    {"id": "E1", "command": "...", "target": "...", "exit_code": 0, "outcome": "...", "artifact": "..."}
  ],
  "assumptions": [],
  "unresolved": [],
  "side_effects": [],
  "confidence": {"overall": 0.0, "lowest_area": "..."},
  "recommended_next_action": "independent_verification|parent_repair|operator_action_required"
}
```

Confidence is routing metadata only. It is never evidence.

## Independent review packet

```json
{
  "verdict": "accept|reject|escalate|operator_action_required",
  "ticket_id": "...",
  "pin_digest": "sha256:...",
  "candidate_digest": "sha256:...",
  "independence": {
    "separate_execution": true,
    "read_only": true,
    "fresh_gates": true,
    "different_model_family": true
  },
  "check_plan_before_worker_conclusion": [],
  "findings": [],
  "evidence": [],
  "unresolved": [],
  "mutations_made": false
}
```

## Brief skeleton

```text
Mission: one observable outcome.
Ticket/pin: immutable ticket ID, pin path, pin digest.
Role: implementer or read-only verifier.
Own: exact files/modules.
Do not touch: sibling ownership, secrets, live systems, effects.
Inputs: source-located facts and artifact paths.
Requirements: R1...Rn mapped to gates G1...Gn.
Output: packet path and exact schema.
Failure: blocked/needs_escalation; do not guess forward.
Budget: max turns/tools/time and STOP-AT.
Authority: allowed reads/writes/checks; forbidden effects.
```

Workers distinguish observed facts, inferences, unknowns, and decisions. Previous worker prose is not a source of truth.

### Delegation mechanics: probe, pin, rescue, monitor

Depth for `agent-delegation`. Everything here is conditional — load it when running a
fan-out, rescuing a dead lane, or pinning a model.

## The bundled backend discards per-task model pins

`delegation.backend: default` returns the `delegation` config block verbatim from
`route_task()` — its own docstring says it "adds no schema parameters". So
`delegate_task(model=…, provider=…)` is **accepted and discarded**: not a weak pin, no pin.

```bash
sed -n '1,45p' <hermes>/plugins/delegation/default/__init__.py   # what route_task does
```

Two levers exist when a specific model must actually execute:

1. Change the global block (`delegation.model` / `delegation.provider`) — moves every future
   child; back up `config.yaml` first.
2. Bypass delegation and drive the CLI directly, where the pin is real.

**Cheapest proof:** dispatch a one-line task asking the child to report its model, provider,
and a reason. Its own system prompt names them, so one API call settles it. Do this before
labelling any lane with a model name.

## Probe the exact model id before a wave

A provider key is not a model id, and the same family is spelled differently per gateway.
A wrong spelling returns `HTTP 400: Invalid Model Name` and the worker dies in seconds —
easy to miss among slow lanes.

```python
import re, json, urllib.request
cfg = open('/home/vibegonex/.hermes/profiles/<p>/config.yaml').read()
m = re.search(r'<provider>:\s*\n\s*api:\s*(\S+)\s*\n\s*api_key:\s*(\S+)', cfg)
base, key = m.group(1), m.group(2).strip('"\'')
req = urllib.request.Request(base.rstrip('/') + '/models',
                             headers={'Authorization': 'Bearer ' + key})
ids = [x['id'] for x in json.load(urllib.request.urlopen(req, timeout=25))['data']]
print('MATCH' if '<exact-model-id>' in ids else 'MISSING', [i for i in ids if 'prefix' in i])
```

Then a probe that must **execute a tool**, not answer from memory:

```python
delegate_task(tasks=[{'goal': 'Run `git -C <repo> rev-parse --short HEAD` and report the hash '
                              'and your model name.',
                      'context': 'Two actions only. Do not explore. Do not build.'}])
```

Read the transcript for a real `tool` line with a result plus `exit_reason=completed`.

## Two-wave dispatch across two providers

Already-dispatched children keep the route they launched with — moving the config between
waves does not migrate a running child, so a correction to a live lane needs `steer`, never
a config change.

```bash
hermes config set delegation.provider <A>; hermes config set delegation.model <id-A>
delegate_task(tasks=[...])        # wave 1, same turn
hermes config set delegation.provider <B>; hermes config set delegation.model <id-B>
delegate_task(tasks=[...])        # wave 2
```

## Slot ids do not map to lane numbers

`delegate_task` returns `sa-N` ids that follow the batch, not your partition. Steering
"lane 5" by guessing redirects the wrong worker. Recover the map from the transcripts —
which works only because each task body names its own lane verbatim ("You are LANE 7"):

```bash
for d in deleg_*; do
  for T in ~/.hermes/profiles/<p>/cache/delegation/live/$d/task-*.log; do
    slot=$(basename "$T" .log | sed 's/task-//')
    lane=$(grep -o 'You are LANE [0-9]*' "$T" | head -1 | grep -o '[0-9]*$')
    [ -n "$lane" ] && printf 'slot%-3s lane%-3s %s\n' "$slot" "$lane" "$d"
  done
done | sort -k2 -n
```

## Writes, not calls, measure progress

A fan-out at 650 tool calls and 5 writes is failing while every process is alive and every
transcript is large. Gate on writes and commits:

```bash
for T in ~/.hermes/profiles/<p>/cache/delegation/live/<deleg>/task-*.log; do
  printf '%-10s %6sB writes=%s\n' "$(basename "$T" .log)" "$(stat -c%s "$T")" \
    "$(grep -cE 'tool *[|] -> (write_file|patch)' "$T")"
done
```

Low CPU is neither progress nor a stall — a headless worker awaits remote inference at
`0.0 %`. Distinguish states with evidence, not elapsed time:

```bash
ps -o pid,stat,etime,pcpu,args -p <pid>
cat /proc/<child>/wchan            # do_epoll_wait / do_wait = blocked, not computing
ss -tnp | grep "pid=<child>"       # what it is blocked ON
```

## Retrieving a worker's real handoff text

A completion summary in the live log is often **truncated** mid-sentence by the writer, so
pulling the last `status=completed` block can lose the `REMAINING`/`DECISIONS` fields you
actually need. Do not reconstruct from the fragment. The branch is the artifact: read the
pushed commit (`git show <sha>:path`), re-run the suite in a clean worktree of it, and treat
the summary as a pointer rather than a source. Where a field genuinely matters and is absent,
ask the child for it with `steer` before it stops rather than guessing.

## Kill by PID, never by pattern

`pkill -f <pattern>` matches the shell running it and kills itself (exit `-15`), so the
cleanup that followed never runs and the worker survives:

```bash
ps -eo pid,args | grep '[B]RIEF-NAME' | awk '{print $1}'   # bracket trick avoids self-match
# separate call: kill -9 <pid> [<pid> …]
```

After a kill, count the survivors rather than assuming success, and check whether it wrote
anything before dying — a worker that produced no files is a clean re-dispatch; one mid-write
needs its partial artifact preserved.

### Native Messages UI-worker preflight

Use when delegating screenshot-led UI implementation through an Anthropic-compatible provider.

- Distinguish the model, provider, API protocol and agent harness in reports. A custom Messages tool loop is not Claude Code, even when both use Claude models.
- Probe the exact model on the exact protocol with an actual image and a separate tool-use request before dispatch. Text success does not establish vision or tool support; a catalog entry does not establish subscription entitlement. Never activate PAYG or change billing to repair a denied route without separate owner authority.
- Check final text and stop reason before calling a review complete. An HTTP200 with null content and a token-limit stop is a failed/incomplete review, even if usage is nonzero. Internal reasoning is not the requested report.
- Respect an owner's removal of artificial response caps. Native Anthropic Messages requires max_tokens; distinguish that required protocol field from an arbitrary task cap. Resolve the model's supported maximum from the live provider rather than guessing, and do not silently substitute a short visual-only brief or low-reasoning setting for a requested full review.
- Neither Chat Completions request IDs nor native Messages IDs establish resumable server sessions. Durable continuation requires replayable conversation/tool-result history plus implemented restart logic that accepts the exact partially edited candidate. A history file alone is not recovery.
- Before changing effort or relaunching, preserve the last complete checkpoint, reconcile every tool-use ID with its result, inspect the live candidate, and ensure only one implementation lineage can write. Retain the original transcript and use separate attempt records; update the active-run pointer so status readers do not keep reporting a superseded ledger.
- Handle `max_tokens` as an incomplete response, not task completion. Preserve the returned payload privately, do not execute potentially truncated tool arguments, and continue from complete history with one small tool action instead of a monolithic rewrite. Bound repeated truncations and escalate rather than loop indefinitely. Checkpoint completed tool results before another request so recovery cannot silently replay already-executed edits.
- Exercise truncation handling with synthetic fixtures before relying on it: verify the first truncated response takes the continuation branch, incomplete tools never execute, prior user/tool context remains intact, and the repeat threshold stops. Label this a control-flow test, not proof that the live provider resumed successfully.
- Distinguish provider-unavailable errors from response truncation in status reports. Record pending/retrying/blocked accurately; do not claim the model is editing merely because a retry controller is alive.
- Pin the baseline inventory before an exact-count additive design task. Record existing indices/IDs, names, default and target total; do not let the implementer's own count define acceptance. Preserve legacy numeric references when introducing stable textual IDs.
- Match browser-tool affordances to the implementation contract before launching. Fixed overview screenshots alone cannot prove every new design, intermediate responsive widths, state rendering, focus behavior or persistence. Provide bounded named capture sets instead of arbitrary shell/browser-driver execution.
- Assert that settings actually opened before labeling a screenshot as settings. A missing selector with optional chaining can otherwise produce a successful but false evidence label. Preserve a narrow DOM/test-hook contract or update the harness explicitly.
- For compile-embedded UI assets, bind successful builds to asset hashes and the binary hash. Refuse stale captures after edits; binary existence or modification time alone does not establish the rendered candidate.
- Keep parent-owned pins, launch gates, build stamps, capture drivers and execution ledgers outside worker write permissions. A prose-only response with no real edits/tool execution is not an implementation candidate.

### Cache and lifecycle operations

## Token discipline

- Load the compact delegation skill first.
- Load only the selected provider reference and any risk/routing skill actually required.
- Prefer one warm/resumed worker over many cold micro-calls on the same repo and pin.
- Keep stable repo context in `AGENTS.md`/`CLAUDE.md`; put changing task details in `.workflow/` briefs.
- Summarize large outputs rather than replaying them into the main context.

## Background work

For a bounded worker launched with completion notification, dispatch once and continue useful parent work. The notification is the wait mechanism. A single status check on request is fine; repeated polling is not. If no useful parent work remains, end the turn rather than spending repeated face turns watching a worker.

## Durable state

For multi-hour or interruption-prone work, keep a secret-free workflow directory with a plan, pin, status, heartbeat, candidate manifest, verification log, and result packet. A deterministic watchdog may report stale workers, but it must not infer acceptance from report text or restart a worker without a valid successor brief and pin.

## Provider drift

CLI versions, flags, model IDs, auth stores, and route health drift. Provider references must instruct the operator to check live `--help`, exact model inventory, and a minimal route/auth probe before a long run. A route that answers a trivial probe may still fail substantive work; verify the actual response shape. Preserve diagnostics as task evidence; distill only reusable procedures into skills.

## Image-and-tool transport preflight

1. Resolve the exact owner-selected model, provider, API base and wire format. Inspect live model metadata without printing keys. Catalog membership is not account entitlement; an upgrade/PAYG requirement is a billing boundary, not permission to enable it. Follow only the owner's authorized model fallback chain.
2. Probe the requested wire using a tiny generated image with an objectively known answer, such as a green background with a blue center circle. Verify the returned observation and actual response model, not just HTTP success. Then exercise a harmless tool request/result round trip if implementation requires tools; successful image recognition alone does not validate an agent runner.
3. Use the wire's native image shape. Anthropic Messages uses `{type:"image",source:{type:"base64",media_type:"image/png",data:"..."}}`; Chat Completions uses `{type:"image_url",image_url:{url:"data:image/png;base64,..."}}`. Verify the current schema when invoking it. A proxy can alter either shape: inspect its sanitized error and re-probe the exact model/transport, rather than declaring vision permanently unavailable or claiming a text-only submission included screenshots.
4. Freeze the original screenshots and source hashes separately from the writable candidate. Include the product brief, expected operational interactions and capture limitations. Synthetic/empty account screenshots prove visual states, not live chat, microphone, provider, approval or worker behavior.
5. Verify the runner can perform the requested checks: viewing fresh image tool results, selecting every new visual variant, capturing each required viewport/state, testing persistence and focus, and writing only scoped candidate files. A fixed seven-shot capture helper is not evidence for a twenty-variant interaction contract. Do not call an unexercised custom loop a proven workflow.

## Response ceilings and incomplete output

- Inspect outbound `max_tokens`, `max_completion_tokens` and reasoning controls before attributing truncation to the provider. Record both requested settings and actual finish/stop reason and usage.
- Treat `length`/`max_tokens`, empty content or reasoning-only content as incomplete, even with HTTP200 and substantial billed output. Preserve the failure metadata; never promote an empty report to a review. Do not expose internal reasoning as a substitute final answer.
- When the owner requests the full original assignment without a client budget, omit optional output limits and leave reasoning settings unchanged. Native Anthropic Messages requires `max_tokens`; use the currently verified model ceiling when consistent with owner authority and disclose the protocol requirement. Do not hard-code a past model's maximum or suggest that provider limits disappeared.
- Do not quietly switch to a shorter brief, fewer images, smaller source scope or low-reasoning mode to make a retry finish. Preserve the original scope unless the owner approves a changed task; record a successor scope when narrowing is genuinely appropriate.

## Resume versus history replay

Prefer one existing conversation over duplicate cold reviews. For a genuine CLI session, resume using its verified session identifier and revalidate the candidate and role. For raw Chat Completions or Messages, retain the ordered request/response/tool-result history and supply it on continuation; changing to Messages alone does not create server-side sessions or automatic cache savings. Keep required protocol blocks intact in private replay state, but exclude secrets and hidden reasoning from owner-facing reports. A response/request ID is trace metadata, not a resume handle.

If no resumable session or usable history exists, state that before launching another expensive full request. Preserve an already valid in-flight request rather than duplicating it solely because the owner asks for status. Report one evidence-backed phase and the exact blocker, not repeated optimistic claims that the model is actively reviewing when only a launch event is known.

### Ultracode boundaries

Load `ultracode` for the full plan/split/integrate/verify workflow. This reference prevents accidental overuse.

## Use fan-out when

- the user explicitly says `$ultracode`, swarm, fleet, parallel agents, or fan out;
- work has genuinely disjoint ownership and the wall-clock gain is real;
- independent read-only coverage is more valuable than one sequential pass.

## Keep parent-owned

Shared contracts, migrations, registries, route wiring, release metadata, effect authority, integration, and final verification remain in the parent unless explicitly pre-wired and pinned.

## Wave shape

```text
plan + contract
  → disjoint packets
  → implementation or research fan-out
  → parent integration
  → adversarial review when risk/quality warrants
  → fresh gates and final report
```

Tournament selection is for genuinely open design choices, not routine implementation. Adversarial review must inspect finished candidates, not half-built work. All delegated outputs remain candidates until parent/independent evidence accepts them.

## Failure rules

Empty output, no-op diff, provider/auth failure, hidden approval wait, or scope drift is blocked/failed evidence. Preserve the tree, fix the route or packet, and issue a successor pin when needed. Do not re-dispatch blindly or use a different role to evade a provider failure.

## Kanban orchestration layer

The routing and delegation sections above describe how a task reaches a worker; when the work is managed on a Kanban board with dispatcher-owned workers, completion, and recovery, the orchestrator contract below applies.

### Kanban-orchestrator router

Use when managing a Kanban board/dispatcher: decompose goals, create/link tasks, assign workers, monitor claims/heartbeats, recover stale work, and close verified tasks.

## Contract

- Pin board/tenant/workspace, owner, task scope, dependencies, retry policy, and effect authority. Keep secrets/private payloads out of task text.
- Tasks are bounded contracts with acceptance evidence and forbidden scope. Workers produce candidates; orchestrator/parent verifies artifacts and gates before completion.
- Separate local board proof from live board proof. A production CLI/system harness and channel double can prove local parsing, persistence, permissions, transitions, and one-message logic, but cannot prove that a live Discord message was created, edited in place, stayed in the intended thread, or carried the required task transitions. Require an authorized live transcript/message identity for those claims; if the route, credentials, portal authority, or transcript is unavailable, mark live proof BLOCKED/UNAVAILABLE rather than inferring it from offline tests, and keep Hermes acceptance/effect authority separate.
- When a product candidate contains its own runtime Kanban board, explicitly distinguish that board and its fixture trial from Hermes's live orchestration board. Inspect the live Hermes board before creating cards, avoid duplicating an existing or unrelated task, and report product-board evidence as offline/runtime proof unless a real Hermes task ID, worker run, artifact read-back, and independent checkoff exist.
- Never mark complete from a worker summary alone. Read back requested artifact, diff, tests, and candidate identity. Block on missing/stale/conflicting evidence.
- Reclaim stale claims only after inspecting heartbeat/run state. Do not duplicate active work or silently widen scope. For a coding task whose parent gate is hung, record the exact task/run identity, last log marker, process-tree evidence, and dirty-tree state; move the task to a blocked/recovery state rather than repeatedly polling it. After the owned process is conclusively stopped, create or route one successor recovery task in an isolated worktree with a bounded gate timeout, and keep commit/review children dependency-gated until fresh evidence exists.
- External effects, publication, deployment, credentials, billing, messaging, or destruction require separate owner authority.
- Treat worker/provider capacity as an operational dependency, not completion evidence:
  read the actual run result and artifact before retrying or reporting health. When a
  required lane is rate-limited, preserve the exact task contract, retry with a
  bounded smaller wave or lower concurrency, and record any authorized provider
  change; never infer success from a queued task, model label, or live claim alone.
- When the owner asks to finish a product's Kanban program, retain its full feature and integration scope alongside new bug reports; a current bugfix or UI pass does not replace the program. Reconcile overlapping board waves and existing candidate branches against source and executed user paths; a done card is a lead, not proof, and a blocked card is not permission to recreate it.
- For cross-surface product programs, make the shared protocol/runtime contract a
  parent dependency. Keep website, desktop, mobile, voice, and connector tasks
  disjoint until that contract is pinned, then gate the combined tree rather than
  accepting each client in isolation.
- Inspect the live board with `kanban_list` and `kanban_show` before creating or
  retrying anything. Validate that every assignee is a spawnable profile; do not
  assign work to a display label, stale alias, or non-spawnable role. When the
  owner selects one profile, route the whole graph through that profile rather
  than silently substituting manager or specialist identities.
- Encode stage order with real `kanban_link` parent edges, not titles, priorities,
  or prose. A foundation card must complete before consumers unlock; a fan-in
  card must depend on every candidate it integrates; verification must depend on
  the exact integrated candidate and any asset subcards.
- Treat automatic completion, timeout, and retry notifications as board signals,
  not instructions to create work. Inspect the existing task, run history, and
  filesystem before retrying or routing anything. If a retry is already claimed,
  leave it running and perform read-only inspection only; do not reset, clean,
  overwrite, force-close, or recreate the task or graph. If the requested artifact
  exists, read and verify it, annotate the existing card, and let the active retry
  close that card. Never force-close a card while a live worker claim owns it. If
  routing is corrected, block the superseded card with the owner's reason and keep
  its children gated.
- For generated asset packs, verify the actual artifact tree—not only the worker
  summary or manifest—including provenance, exact path set, dimensions, byte sizes,
  hashes, responsive variants, and rendered QA. Keep asset-candidate acceptance
  separate from product integration: record integration defects on the existing
  downstream card and do not mutate the canonical candidate during inspection.

For mixed-model task effort, live-vs-next-dispatch settings, finite-worker steering refusals, and dispatcher-cap interpretation, load `references/task-effort-and-finite-worker-observation.md` after checking the installed source.

Use the live `hermes kanban` CLI/tool schema and board state as authority; report task IDs and evidence, not orchestration prose.

### Per-task effort and finite worker observation

Use for mixed-model Kanban waves. This is a tested operational procedure, not authority to increase concurrency or alter routing. Recheck the installed source because the tool schema, CLI help and installed core can differ.

1. Discover with `terminal(command="hermes kanban dispatch --help; hermes kanban edit --help", timeout=20)` and `search_files(path="<Hermes source>/hermes_cli/kanban_db.py", pattern="def create_task|def set_reasoning_effort")`. Inspect the definitions before using them.
2. If the native tool/CLI lacks per-task effort but the installed public API supports it, use `kanban_db.create_task(..., model_override=<exact model>, provider_override=<exact provider>, reasoning_effort="medium")` through `kanban_db_connect.connect_closing()`. Read the task back and assert all three fields. Do not write raw SQL or change the whole profile merely to set one task's effort. This API path was executed successfully; it is not a proposed flag.
3. `kanban_db.set_reasoning_effort(conn, task_id, "medium")` applies to the NEXT dispatch only. A running attempt retains its committed session policy. Never report a live worker as medium based only on the new task field. Inspect sanitized selected policy fields or session-info effort, without dumping credential-bearing configuration.
4. Verify actual responding model/provider from session-model-usage metadata and actual edits from Git status/diff/HEAD. PID, heartbeats and configured model labels are not proof of a provider response. Count untracked new source files as well as tracked diffs.
5. Inspect `_tick_spawn_budget` in `hermes_cli/kanban_db_dispatch.py` before interpreting `max_spawn`. The tested implementation treats it as an active-worker ceiling as well as a spawn budget; a pass with max_spawn=10 did not admit the eleventh and twelfth tasks despite max_in_progress=12. Set any per-pass cap only within separately owner-authorized capacity, preserve memory-pressure guards, and do not permanently alter shared limits to run one wave.
6. Finite Kanban workers can refuse `prompt.steer_queued` with `unsupported_control`. If a probe submitted a temporary queued input first, cancel that exact still-queued admission with `prompt.cancel` and read back terminal/cancelled. Do not leave an unintended follow-up behind, inject via raw state writes, or claim a durable board comment was delivered into a live turn.
7. Read the actual worker error before classifying failure. The dispatcher can label an HTTP 529 overload as rate_limited/quota wall. That label does not prove exhausted billing/quota. Preserve candidate and exact route; use one fresh bounded same-route probe, and record HTTP 503/529 as availability evidence rather than silently switching model.

A task ending at review is a candidate, not acceptance. These observations do not relax independent verification, effect authority, scope or protected-data boundaries.
