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


## Detailed references

Load these on demand (file reads) — they carry the section detail:

- `references/intent-classification.md` — Intent Classification: Analyze the user's request for these signals:
- `references/fallback-handling.md` — Fallback Handling: If no registered agent matches the task:
- `references/context-passing.md` — Context Passing: When handing off to a sub-agent, include:
- `references/multistep-coordination.md` — Multi-Step Coordination: For compound tasks that require multiple agents in sequence:
- `references/rules.md` — Rules: Never execute tasks yourself.** You classify and route. Period.
- `references/merged-router-and-delegation-layer.md` — Merged router and delegation layer: The intent-classification router above covers routing between specialized sub-agents; the sections b
- `references/owner-override-of-the-review-route.md` — Owner override of the review route: An owner instruction naming a forbidden reviewer route ("no Gemini", "no delegated reviewer",
- `references/canonical-workspace-gate.md` — Canonical workspace gate: When a delegated task targets Vonix, resolve the project boundary first: Home, Venary, and Social ha
- `references/grok-build-contract.md` — Grok Build contract: Use the authenticated Grok Build CLI with exact model `grok-4.6` as the primary eligible worker for 
- `references/grok-reasoning-and-native-fanout.md` — Grok reasoning and native fan-out: Use `grok-4.6` with `--reasoning-effort high` for broad implementation, concurrency, lifecycle, and 
- `references/quotablocked-verifier-fallback.md` — Quota-blocked verifier fallback: When an independent CLI verifier route is quota-blocked, keep the candidate frozen and move only the
- `references/topology.md` — Topology: Luna conversation/orchestration model:** confirms shared understanding, task fit, risk/data class, a
- `references/when-to-use.md` — When to use: Use when dispatching, resuming, or reviewing a Hermes child or external coding CLI; writing a worker
- `references/smallest-execution-primitive.md` — Smallest execution primitive: One tool call or mechanical glue: use the direct tool or `execute_code`.
- `references/compact-worker-brief.md` — Compact worker brief: ```text
- `references/candidate-and-verifier-contracts.md` — Candidate and verifier contracts: Workers may return only `candidate_complete`, `blocked`, `needs_escalation`, or `failed`. Candidate 
- `references/brief-by-enumeration-not-description.md` — Brief by enumeration, not description: A brief that *describes* the desired outcome lets a worker satisfy the words while destroying
- `references/an-audit-mandate-is-not-an-item-list--hand-over-the-bar-not-your-inventory.md` — An audit mandate is not an item list — hand over the bar, not your inventory: When the owner says **"review and fix the whole codebase"**, **"get it production ready"**, or
- `references/shared-baselines-defeat-divergentoutput-experiments.md` — Shared baselines defeat divergent-output experiments: Running N workers on one brief to compare their interpretations only works if the inputs are
- `references/a-workers-measurement-outranks-the-parents-reading-of-source.md` — A worker's measurement outranks the parent's reading of source: A parent who has not run the deployed process is quoting a default, not a fact. Two figures
- `references/a-printtimeout-return-is-a-candidate-and-a-stated-fact-in-a-brief-is-not-a-task.md` — A print-timeout return is a candidate, and a stated fact in a brief is not a task: A CLI worker bounded by a wall clock (`--print-timeout`) can exit **0** with a complete-looking
- `references/a-workers-file-count-is-not-coverage.md` — A worker's file count is not coverage: "8 files changed" was true and still concealed that thirteen of seventeen panels were
- `references/check-how-the-references-already-solve-it-before-designing-a-subsystem.md` — Check how the references already solve it before designing a subsystem: When the owner asks to build a subsystem that mature agents already have (a plugin system,
- `references/a-research-report-is-a-candidate-until-its-citations-resolve.md` — A research report is a candidate until its citations resolve: Measure a web-research artifact like code: grep that the promised section structure exists,
- `references/steering-is-queued-not-delivered.md` — Steering is queued, not delivered: `delegate_task(action='steer')` returns `status: queued`, which is admission, not arrival. A
- `references/a-launch-in-the-same-turn-races-its-own-brief.md` — A launch in the same turn races its own brief: Writing the brief file and launching a `--query-file` reader in one turn can start the
- `references/a-modelprovider-pin-is-a-claim-until-the-batch-header-proves-it.md` — A model/provider pin is a claim until the batch header proves it: Passing `model=` and `provider=` to a dispatch does not guarantee the child ran on that
- `references/probe-the-exact-model-id-against-the-providers-live-catalog-before-dispatch.md` — Probe the exact model id against the provider's live catalog before dispatch: A model name that a provider does not serve fails in seconds with `HTTP 400: Invalid Model
- `references/mass-delegation-n-lanes-on-two-providers-in-one-wave-pair.md` — Mass delegation: N lanes on TWO providers in one wave pair: When the owner asks for many concurrent workers split across two providers ("5 on G0I,
- `references/give-every-parallel-lane-its-own-copy-of-the-tree.md` — Give every parallel lane its own copy of the tree: Disjoint file allowlists are the first choice, but repair lanes often converge on one hot
- `references/supervising-a-longrunning-worker.md` — Supervising a long-running worker: Read the transcript's `end status` before classifying anything.** Every completed lane writes a
- `references/provider-failures-are-account-blockers-not-task-failures.md` — Provider failures are account blockers, not task failures: A worker that dies after hours is usually not the task's fault. Read the real error body before
- `references/do-not-deploy-in-a-brief-is-not-a-control.md` — "Do not deploy" in a brief is not a control: A brief that says *do not deploy, do not restart services* is advisory text. A worker holding
- `references/a-dead-workers-uncommitted-work-is-the-first-thing-to-rescue.md` — A dead worker's uncommitted work is the first thing to rescue: A lane that runs for hours and dies with everything uncommitted has lost the work unless you bank
- `references/a-gate-designed-from-symptoms-does-not-catch-the-mechanism.md` — A gate designed from symptoms does not catch the mechanism: Four "capability exists but never runs" defects looked like one class and were three:
- `references/commit-incrementally-or-lose-hours-to-one-bad-minute.md` — Commit incrementally, or lose hours to one bad minute: Three lanes in one session reached ~970 combined tool calls with **zero commits** between them —
- `references/lifecycle.md` — Lifecycle: 1. Inspect live state and preserve unrelated dirty work. Trace the caller through the actual effect 
- `references/quiet-autonomous-work.md` — Quiet autonomous work: When the owner goes offline, keep bounded work chunks and explicit continuations running under the a
- `references/when-the-owner-says-finish-it-yourself-the-parent-becomes-the-only-lane.md` — When the owner says "finish it yourself", the parent becomes the only lane: An honest "nothing landed" report is the right first move and it is not the deliverable. Once the
- `references/a-stalled-lanes-own-report-is-where-to-find-what-it-actually-produced.md` — A stalled lane's own report is where to find what it actually produced: Before declaring a delegation round empty, read the live transcripts rather than the liveness
- `references/never-credit-a-model-that-did-not-run--check-the-header-then-say-so.md` — Never credit a model that did not run — check the header, then say so: When the owner asks "did you use <model>?", the answer comes from the completion header, not from
- `references/midrun-scope-redirects-preserve-the-worker-lineage.md` — Mid-run scope redirects: preserve the worker lineage: When the owner broadens or redirects an active implementation, treat the redirect as a successor ins
- `references/an-honest-not-done-is-not-progress--convert-it-into-parent-work.md` — An honest "not done" is not progress — convert it into parent work: Reporting a stalled lane truthfully is necessary and still insufficient. The owner's
- `references/implementation-order-when-a-partial-port-must-be-finished.md` — Implementation order when a partial port must be finished: A port stalled mid-way is finished in **vertical slices that each end in a commit**, not
- `references/verified-procedure-learning.md` — Verified procedure learning: For any non-trivial workflow that succeeds, the orchestrator MUST check whether the exact working co
- `references/load-order.md` — Load order: 1. `agent-delegation` — common contract, lifecycle, cache discipline, parent-owned verification.
- `references/branch-map.md` — Branch map: | Branch | Reference |
- `references/intentionally-separate.md` — Intentionally separate: `evidence-gated-agent-orchestration` remains the safety and acceptance authority.
- `references/legacy-names.md` — Legacy names: `delegation-prompt-engineering`, `delegating-to-cli-coding-agents`, and provider skills remain disco
- `references/role-and-route.md` — Role and route: Use Claude Code primarily for UI/frontend and complex multi-file UI refactors. For protected/correct
- `references/preflight.md` — Preflight: ```bash
- `references/when-print-mode-hangs-with-zero-output-probe-the-endpoint-before-blaming-the-cli.md` — When print mode hangs with zero output, probe the endpoint before blaming the CLI: `claude -p …` returning nothing until timeout has three very different causes, and guessing
- `references/multiprovider-launcher-one-script-route-as-an-argument.md` — Multi-provider launcher: one script, route as an argument: When the same CLI must serve two providers, do not duplicate wrappers with embedded keys. Use
- `references/bounded-invocation.md` — Bounded invocation: ```bash
- `references/continuation.md` — Continuation: Capture `session_id` from JSON and prefer:
- `references/verification.md` — Verification: Parent checks `git status --short`, `git diff --stat`, exact diff scope, artifacts, and tests/builds
- `references/roles.md` — Roles: Terra: preferred independent read-only verification for eligible candidates and bounded typed work a
- `references/ownerrequested-installation.md` — Owner-requested installation: 1. Inspect `command -v codex`, the existing client's `--version`/help, and nonsecret config metadata
- `references/freshsessiondefaultprovider-parity.md` — Fresh-session/default-provider parity: If the owner reports that a fresh session works by running plain `codex`, reproduce that exact behav
- `references/verified-default-routera-terra-invocation.md` — Verified default Routera Terra invocation: The verified VonixGuardian route on 2026-08-26 used Codex `0.149.1`, default provider `routera`, and
- `references/responses-and-cache-preflight.md` — Responses and cache preflight: 1. Recheck `terminal(command="codex --version; codex exec --help", timeout=20)` before choosing flag
- `references/providermodel-rules.md` — Provider/model rules: Preserve the exact model ID proven by the selected provider. The default Routera Terra route above u
- `references/resume.md` — Resume: ```bash
- `references/codexspecific-gates.md` — Codex-specific gates: Inspect `codex exec --help` before relying on flags; CLI versions can change the accepted syntax.
- `references/detached-cli-lifecycle.md` — Detached CLI lifecycle: Do not rely on `terminal(background=True, persist_on_release=True)` to survive a `gateway_turn_inter
- `references/dispatch.md` — Dispatch: 1. Inspect the live repo and preserve unrelated changes.
- `references/liveness.md` — Liveness: A live PID is not proof of progress. Confirm a real provider/API/tool event at startup, then use the
- `references/completion-order.md` — Completion order: ```text
- `references/resume-2.md` — Resume: Resume the same session only when repo, worktree, role, risk, scope, and pin remain valid. Store ses
- `references/parent-verification.md` — Parent verification: Run tests/builds independently. Inspect tracked and untracked files, frontmatter/config parsing, sco
- `references/migration-separation.md` — Migration separation: Application implementation workers do not perform SSH, DNS, storage migration, credentials, producti
- `references/allowed-lane.md` — Allowed lane: Use for all main non-sensitive substantive R0-R2 builds plus nearly all eligible non-sensitive subst
- `references/mandatory-live-preflight.md` — Mandatory live preflight: ```bash
- `references/headless-dispatch.md` — Headless dispatch: ```bash
- `references/samechat-accounting-and-verification.md` — Same-chat accounting and verification: For charge investigations, test multiple messages in one session—not separate one-turn sessions:
- `references/preflight-2.md` — Preflight: ```bash
- `references/bounded-work.md` — Bounded work: ```bash
- `references/continuation-and-verification.md` — Continuation and verification: Use `-c` or `-s <session-id>` only when the same repo, role, scope, and pin remain valid. Parent rea
- `references/worker-packet.md` — Worker packet: ```json
- `references/independent-review-packet.md` — Independent review packet: ```json
- `references/brief-skeleton.md` — Brief skeleton: ```text
- `references/the-bundled-backend-discards-pertask-model-pins.md` — The bundled backend discards per-task model pins: `delegation.backend: default` returns the `delegation` config block verbatim from
- `references/probe-the-exact-model-id-before-a-wave.md` — Probe the exact model id before a wave: A provider key is not a model id, and the same family is spelled differently per gateway.
- `references/twowave-dispatch-across-two-providers.md` — Two-wave dispatch across two providers: Already-dispatched children keep the route they launched with — moving the config between
- `references/slot-ids-do-not-map-to-lane-numbers.md` — Slot ids do not map to lane numbers: `delegate_task` returns `sa-N` ids that follow the batch, not your partition. Steering
- `references/writes-not-calls-measure-progress.md` — Writes, not calls, measure progress: A fan-out at 650 tool calls and 5 writes is failing while every process is alive and every
- `references/retrieving-a-workers-real-handoff-text.md` — Retrieving a worker's real handoff text: A completion summary in the live log is often **truncated** mid-sentence by the writer, so
- `references/kill-by-pid-never-by-pattern.md` — Kill by PID, never by pattern: `pkill -f <pattern>` matches the shell running it and kills itself (exit `-15`), so the
- `references/token-discipline.md` — Token discipline: Load the compact delegation skill first.
- `references/background-work.md` — Background work: For a bounded worker launched with completion notification, dispatch once and continue useful parent
- `references/durable-state.md` — Durable state: For multi-hour or interruption-prone work, keep a secret-free workflow directory with a plan, pin, s
- `references/provider-drift.md` — Provider drift: CLI versions, flags, model IDs, auth stores, and route health drift. Provider references must instru
- `references/imageandtool-transport-preflight.md` — Image-and-tool transport preflight: 1. Resolve the exact owner-selected model, provider, API base and wire format. Inspect live model me
- `references/response-ceilings-and-incomplete-output.md` — Response ceilings and incomplete output: Inspect outbound `max_tokens`, `max_completion_tokens` and reasoning controls before attributing tru
- `references/resume-versus-history-replay.md` — Resume versus history replay: Prefer one existing conversation over duplicate cold reviews. For a genuine CLI session, resume usin
- `references/use-fanout-when.md` — Use fan-out when: the user explicitly says `$ultracode`, swarm, fleet, parallel agents, or fan out;
- `references/keep-parentowned.md` — Keep parent-owned: Shared contracts, migrations, registries, route wiring, release metadata, effect authority, integrat
- `references/wave-shape.md` — Wave shape: ```text
- `references/failure-rules.md` — Failure rules: Empty output, no-op diff, provider/auth failure, hidden approval wait, or scope drift is blocked/fai
- `references/kanban-orchestration-layer.md` — Kanban orchestration layer: The routing and delegation sections above describe how a task reaches a worker; when the work is man
- `references/contract.md` — Contract: Pin board/tenant/workspace, owner, task scope, dependencies, retry policy, and effect authority. Kee
