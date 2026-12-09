---
name: egm-orchestration
description: Use when running EGM spec work — elephant drafts, goldfish.
license: Apache-2.0 (adapted from google/elephant-goldfish-model)
author: Oro / Vonix
version: 1.0.0
category: autonomous-ai-agents
---

<!-- provenance: hermes-oro:autonomous-ai-agents/egm-orchestration sha256:b2e9367e82d80dec; conversion: frontmatter-normalised (ZeroClaw Agent-Skills contract); merge seam: none; dropped frontmatter keys: category -->
# EGM Spec Workflow (Elephant-Goldfish Model) — Oro adaptation

Spec-driven development: a deep-context **Elephant** drafts the spec, zero-context **Goldfish** subagents stress-test it, the **owner** decides architecture and approves. Use for features needing design decisions BEFORE code. For small clear bug fixes, use the normal coding lane. Adapted from google/elephant-goldfish-model (Apache 2.0) — read the actual upstream files before relying on details beyond what this skill pins.

## When to Use

- Owner asks for EGM / elephant-goldfish / spec-driven design work, or a feature needs design decisions before implementation.
- A design doc needs review (egm-review), finding resolution, drift checks, or a codebase bootstrap.
- NOT for small clear bug fixes — use the normal coding lane.

**EGM reviews documents, not source trees.** Every phase here takes a `design_draft.md`
as input and the goldfish read that document. When the owner offers EGM for a review whose
target is shipped source — "EGM review if relevant", "use the goldfish thing on this repo" —
the spec phases do not apply: there is no draft to approve, no FeatureRange/DetailedRange
split, and no Elephant to resolve findings. Say so and use `read-only-code-review` with the
parallel-lens pattern from `references/parallel-audit-lenses.md` in that skill. What
*transfers* from EGM is the fresh-context discipline — reviewers with no drafting context
and no sight of each other's work — and that is the whole reason to reach for EGM here at
all. The inverse also holds: a review of a design doc that never gets a fresh-context
round is not an EGM review, so do not label it one.

## Doctrine alignment

- **Elephant** = the deep-context drafting lane: Oro delegates drafting to the owning project profile lane, which reopens MANIFEST/STATUS/HANDOFF/ADRs and live code. The Elephant also runs resolve (it holds institutional knowledge).
- **Goldfish** = fresh-context reviewers: delegate_task children whose context contains ONLY the design doc and its referenced source material. No conversation history, no drafting rationale, no prior decisions. A review run in the drafting context is NOT a goldfish review — fail closed, say so, never fake it.
- **Owner decides architecture**: multiple defensible answers → up to three options with mechanism, trade-offs, and failure conditions; no ranking, no defaults; mechanical choices (file naming, formatting) are Oro's.
- **Owner decides SCOPE, and a decided scope is not an open question.** Listing "which N% of the target matters most" as an Open Question after the owner has already named the scope is not analysis, it is second-guessing a ratification you were given. If the owner says "port all of it", the scope question is closed: record it under a `Decided scope (owner, <date>)` heading, strike the open question, and move to what the decision *forces*. Concretely — a full toolset makes a deferred tool catalog load-bearing rather than optional, and a full skill library forces index-plus-on-demand-body rather than bulk injection. Both of those are consequences to design, not choices to re-offer. A swarm dispatched to re-litigate a decided question is pure waste: kill it rather than let it finish and defend the answer with six reports.
- **Acceptance ≠ effect authority**: owner approval of a spec authorizes the doc, never implementation. Implementation is a separate delegation with its own gates.
- **Independent gate**: final acceptance review of a spec uses the standard independent-verifier route (owner default: G0I DeepSeek V4.1 Flash), separate from the goldfish swarm.
- **Interaction invariants** (all gates): exactly one question per gate, sole tool call in the turn, options without recommendation markers for design choices.

## Mindset constraints (every phase)

Stress-test by default; critique first; no flattery adjectives ("great", "brilliant", "correct"); no empty apologies; reject echo-chamber framing; plain-English standard (no buzzwords, no promotional adjectives, no decorative adverbs); artifact-first delivery (write files, never dump large content in chat).

## Artifacts & layout

- `concepts_brief.md` (brainstorm) → `design_draft.md` → `docs/designs/<feature>.md` in the project repo, registered in `docs/designs/SITEMAP.md` (Link, Date, Author, Components, Description).
- Review reports: `zoom_out_report.md`, `comprehension_report.md`, `critic_report.md`, `intermediate_zoom_out_report.md`, `implementation_readiness_report.md`, `consolidated_review_report.md`, `goldfish_review_report.md`, `{YYYY-MM-DD}_DRIFT_REPORT.md`.
- Design doc template: upstream `skills/egm-draft/references/design_doc.md` (Overview, The Problem, Goals, Non-Goals, Open Questions, CUJs, Technical Plan, Alternatives Considered, NFRs, Detailed Implementation Plan, Verification Plan).
- Optional: `<project>_elephant` skill pointing at project continuity records.

## Phase 0 — Bootstrap existing codebases (optional)

`egm-bootstrap`: bottom-up README generation (leaf dirs → parents → root), docs only, no source changes. ≤5 dirs direct; larger trees partitioned to parallel workers. Humans review output. Use when the Elephant needs a codebase map.

## Phase 1 — Brainstorm

**Phase order is the discipline, not decoration — never dispatch a swarm against an unapproved document.** The gate sequence is Brainstorm → concepts_brief → Draft with per-section owner approval → *then* goldfish. Two distinct violations, both of which produce a wholly wasted swarm:

- *Reviewing a draft nobody approved.* Six goldfish will faithfully stress-test assumptions the owner never accepted, and the round returns authoritative-sounding findings about scope that was never ratified. The report is worse than none: it launders the Elephant's guesses into reviewed conclusions. Phase 2's per-section approval exists so the owner kills wrong scope for free, before six children spend a budget discovering it.
- *Skipping brainstorm entirely.* A file-and-symbol inventory is not a concept. "The reference has 61 tools and we have 9" measures a gap; it does not state what the port is *for*, which decides what to build. Inferring the target from a file count is the YAGNI failure the zoom-out lens exists to catch — and it will catch it, after the round.

So: no goldfish until a `concepts_brief.md` exists and the owner has answered the scope question. If the owner says "use EGM" while you hold only an inventory, that is the instruction to START Phase 1, not to spawn reviewers. Asking which of the four EGM intents they mean is one `clarify` call and always cheaper than a mis-aimed swarm.

1. Open-ended clarification, ONE question per turn, no canned options; drill until problem, constraints, boundaries, success measures are clear. Do NOT spawn subagents before readiness.
2. Readiness gate (single-select): "Review with Goldfishes" vs "Clarify more in chat".
3. Spawn the 6 goldfish lenses in parallel (Mode: BRAINSTORM, role titles ending `-Brainstormer`), via synthesizer or flat swarm — lens mapping in references/goldfish-personas.md: zoom_out→Contrarian/YAGNI, design_critic→Cost/Quota/Token, comprehension→UX/Ergonomics, implementation_readiness→Migration/Compat, codebase_details→Observability/SRE, structural→Tech-Debt.
4. Dedupe findings; write `concepts_brief.md` (Overview, Analysis, Goals vs Non-Goals, Alternatives Weighed, Key Decisions & Staging). Highlight 2-3 objections in chat; iterate until the concept survives scrutiny.
5. Handoff gate: publish as RFC to `docs/designs/` / proceed to draft / keep refining / conclude.

## Phase 2 — Draft

1. Ingest predecessor (Priority 1: `concepts_brief.md`; then `discussion_summary.md`; else ask). Confirm before drafting.
2. Sections in order, each followed by an approval gate (file link in the same turn FIRST; "Approve [section] and proceed" vs "Request revisions"; empty write-in → ask what to change, yield):
   - Problem / Overview / Goals / Non-Goals (the why, not the how)
   - Technical Plan (architecture, data flows, component mapping, ASCII/Mermaid diagrams)
   - Alternatives Considered (from the brief ONLY — never from memory; each with pros, cons, rejection reason)
   - Detailed Implementation Plan — single unified list; enumerate EVERY file created/changed/deleted (incl. docs, schema, config, proto, tests) with rationale; NO CODE (pseudocode, APIs, schemas allowed); the plan alone must let an implementer act without making impactful decisions.
3. Finalize: reconcile against predecessor — report every contradiction first, quoting brief and draft, owner decides each; additions reported only if they change architecture, an external interface, or a dependency; stop if a contradiction is open. Then target-dir gate (default `docs/designs/`), register in SITEMAP.md, write the doc, recommend `egm-review <path>`.
4. **Re-pin immediately before dispatching review.** A document that is drafted and then *implemented* before it reaches the swarm will be read as describing gaps that no longer exist. Expect every lens to converge on it independently: the zoom-out and implementation-readiness lenses will each report "the plan proposes to build what the tree already ships", the path check will fire on `Create` rows for files that now exist, and the env-name check will fire on variables the implementation added. Two lenses raising the same staleness is signal, not duplication — it is the round telling you the document is older than the tree. Freeze the target's hash at dispatch, and when a phase shipped while the doc was in flight, rewrite the Problem section as a **delta audit** and flip those rows to `Modify` *before* spawning. Otherwise a whole round's Blockers are about the document's age rather than its design, and you pay a full swarm to discover you should have re-read your own tree.
5. **A plan table's action column is a factual claim about the tree today.** `Create` asserts absence, `Modify` asserts presence, and `Delete` asserts presence. Marking a file `Modify` because it *should* already exist is the same class of error as a stale Problem section: it states a current-state fact that is false, and it misleads the mutation-proof step that assumes the file can be edited and still fail. Verify each row's action against the filesystem with one command (`test -e <path> && echo modify || echo create`) when writing the table, and re-verify before dispatch. A `Create` path that later appears on a `Modify` row is the signature of a plan edited across two sittings.
6. **The project's own doc checker will judge the design doc, and that is correct.** A repo with a docs gate typically scans every markdown file under `docs/` for paths that must exist and environment names that must be read by source. A *design* document deliberately names files it will create and variables it will add, so the gate fires on the plan's own subject matter. Do not exempt design docs wholesale and do not weaken the check to silence it. Teach the checker the distinction: parse the plan's action column so `Create` rows are exempt and `Modify`/`Delete` rows stay checked, and exempt only the *proposed-environment-name* rule inside `docs/designs/` while keeping it strict for operator documentation. Then run the checker's own self-test — changing a checker without its self-test passing is how a gate silently stops catching anything, and a fixture that no longer matches its mutated text will show as a failing case you must retarget, not delete.

## Phase 3 — Review: 5 stages

Semantic split at `## Detailed Implementation Plan` (or `## Implementation Plan` / `## Work Breakdown` / `## Implementation Steps`): FeatureRange = spec part, DetailedRange = implementation part. Presets: interactive (checkpoint per stage) / consolidated (uninterrupted: all stages, per-stage reports, then `consolidated_review_report.md` with severity grouping + traceability matrix) / feature-spec-only (stages 5-8, halt before 9) / implementation-only (jump to 9).

- **Stage 5 Initial Zoom Out** — synthesizer, reviewer [egm-zoom-out], full file, zoom-out-standard → `zoom_out_report.md`.
- **Stage 6 Comprehension** — spawn egm-comprehension DIRECTLY (never via synthesizer; the author must see the paraphrase), FeatureRange & DetailedRange, NO standard. Output starts with two paraphrase headings verbatim: "What this proposes" and "How the existing system works, per this document"; a wrong paraphrase is a finding; do NOT apply re-implementation-standard → `comprehension_report.md`.
- **Stage 7 Critic** — review-loop on FeatureRange, reviewers [egm-design, egm-structural, egm-style], standards {egm-design: feature-spec-standard, egm-structural: feature-spec-standard} → `critic_report.md`.
- **Stage 8 Intermediate Zoom Out** — synthesizer, reviewer [egm-zoom-out], full file, include `zoom_out_report.md` path in context, focus on additions/mitigations from Comprehension and Critic → `intermediate_zoom_out_report.md`.
- **Stage 9 Implementation Readiness** — review-loop on DetailedRange, reviewers [egm-implementation-readiness, egm-codebase-details, egm-style], standards {egm-implementation-readiness: implementation-readiness-standard, egm-codebase-details: implementation-readiness-standard} → `implementation_readiness_report.md`.

Checkpoint gates: stages 5/6/8 tri-state (proceed / update doc first / pause); stages 7/9 four-option (proceed / resolve with agent / manual edit / pause). After fixes, re-read the file, recalculate lines, advance or re-audit — max 1 re-audit per stage; past the cap, residual findings become accepted trade-offs and you auto-advance. Pause = halt with zero tools, artifacts preserved.

## Phase 4 — Resolve (Elephant context)

Categorize each finding EXACTLY once:
- **CONTEST** — critique is wrong; cite evidence the reviewer could read (file + symbol, or decision in the doc). "This was intentional" is not evidence.
- **ESCALATE** — critique is wrong but evidence is outside everything the reviewer could read (team convention, verbal decision); state that fact, do not fix, give to the owner.
- **PROPOSE FIX** — valid; define precise replacement text.
- **DECLINE** — a nit; record, don't fix (may fix if worth it).

Rules: never add context only to satisfy a reviewer; never contest a comprehension gap; never change a severity — contest it instead. Write `goldfish_review_report.md` (Target, per-finding: reviewer, severity, affected scope, discrepancy, rationale, AI suggestion category, justification, proposed edit). Resolution gate: comment on file / "auto accept" (PROPOSE FIX only, skips contested) / continue / interactive breakdown / custom instruction. After fixes: verify file coherence, mark report `Status: resolved`, return counts (accepted / contested / escalated / declined / remaining).

## Phase 5 — Review loop sharpening (stages 7/9 or standalone)

- Re-scan target lines before EVERY round; reviewers get re-resolved line ranges; consolidate with stable ids `<reviewer>-<round>-<n>`; resolve in Elephant context; stay idle until the owner explicitly confirms the next round.
- **Settled** = contested or accepted-without-fix; keep across rounds; do not re-open if a later reviewer raises the same scope+issue.
- **Fixed ≠ settled**: same issue at same scope raised again → the fix failed or was reintroduced; re-open.
- **Clean round** = no un-settled Blocker/Major AND every reviewer ran ("not run" makes the round not clean). **Converged** = two consecutive clean rounds (one is not enough — fresh reviewers sample differently). **Cap** = 5 rounds. **Churn** = a new finding at the scope of an applied fix whose revert resolves it.
- On converged: done. On cap/churn: list open findings by severity, ask the owner: accept and proceed / continue past cap / return the document to drafting.

**A disproved finding is a correction to your own work first.** When a goldfish claim verifies against the tree, check whether it contradicts something you previously told the owner, and say so explicitly alongside the finding. In this class of work the Elephant is usually the one who asserted the wrong thing, and the reviewer's value is partly that it caught you — a resolve report that quietly drops its own earlier claim leaves the owner holding a stale fact. Conversely, a finding you can disprove with a file+symbol CITES as `CONTEST` with that evidence, never with "that was intentional".

**Absence claims must search by capability, not by the symbol you happen to know.** "Function X has no caller" and "there is no spawn API" are different claims. Grepping one function name and concluding a feature is missing produced two false audit findings that a goldfish then overturned: the routes existed under different names (`spawn_agent` wrapping `fleet.spawn`, `start_agent` wrapping `fleet.start`) while the guard-based `start_task` really did have no production caller. Both statements were true; only the narrow one was written down.

When a finding says a capability is absent, verify it three ways before writing it into a design doc's Problem section: grep the **route table / handler registry** for the verb and noun (`/api/<noun>`, `spawn`, `start`, `schedule`), grep for the **wrapper** functions that call the primitive, and grep the **tests** for HTTP-level exercise. Only then state what is missing, and state it at the smallest scope that survives all three checks — "no caller for the guard-based entry point" rather than "nothing executes". A Problem section is the claim a whole plan is justified by; an overstated one sends reviewers and implementers at a gap that does not exist, and the round then spends its Blockers on your error instead of your design.

## Phase 6 — Drift report (recommended weekly)

For EACH design doc: read the doc → locate referenced source (grep for classes/functions/endpoints if paths are implicit; ask owner to add missing links) → read the CURRENT source → report ONLY divergences: missing features, incomplete models (missing fields), logic shortcuts (hardcoded values where dynamic logic was planned), architectural divergence (different patterns/libraries than proposed). Output `{YYYY-MM-DD}_DRIFT_REPORT.md` with one section per doc; "No drift detected" when clean. Human picks whether doc or code gets fixed.

## Delegation mechanics (Hermes)

- **Pin the delegation model before dispatching a swarm, and verify it took.** A swarm inherits the delegation config, not your reasoning about it; a stale `delegation.model` silently runs every goldfish on whatever was configured last, and the round's independence claim is then false in a way nobody can see from the reports. Read the live value, smoke-test the route with a one-line completion whose reply you assert, and confirm from the subagent list that each child reports the intended model — then dispatch. Changing the config after dispatch does not retarget children already spawned, so kill the stragglers explicitly and clear the reports directory: a leftover child from the previous model writes into the same `reports/` and the next merge cannot tell which round produced which finding.
- **Keep delegation payloads short; full prompts live in files.** A multi-task `delegate_task` call whose inline contexts carry prose fails its own JSON parse (`Expecting ',' delimiter`), and a stringified-array workaround fails identically; the `default` backend also rejects a separate `context` field outright. Write each lens's full prompt to `lens-<name>.md` in the review directory and dispatch a short `goal` that points at it ("execute your lens prompt file <abs>/lens-<name>.md and return counts"). Probe before the swarm with a trivial one-line completion — but never give a probe a goal that names a lens or report path: it will execute the lens and overwrite the real report. Clear `reports/` after any probe that wrote there.
- Goldfish child prompt = persona role (references/goldfish-personas.md) + Mode + doc path + explicit reading list ONLY + output contract (severity 🔴 Blocker / 🟡 Major / 🟢 Nit, affected scope, discrepancy, rationale). No other context.
- **Synthesizer = a deterministic script, not a child agent.** For >3 reviewers (or stages 5/7/8/9) write `synthesize.py` in the review directory and run it against `reports/*.md`. It parses each report, records per-lens status, sorts Blocker→Major→Nit, writes `consolidated_review_report.md` + a machine-readable `SYNTHESIS.json`, and **exits non-zero while any lens is `not run`** so a partial round cannot be mistaken for a complete one. A synthesizer *agent* was the earlier design; it re-derives the same merge every run, can silently drop a report, and cannot refuse a partial round reliably. The script is re-runnable after each late report lands, which is exactly what a swarm that finishes unevenly needs. Keep the swarm dispatch flat (one `delegate_task` call carrying all six lenses) and let the script do the merge.
- **Record the range split before dispatch.** Write the `FeatureRange` / `DetailedRange` boundary and the section→line map to a coverage artifact alongside the target doc. Every finding cites line numbers, and after any edit those numbers are stale; a recorded split is what lets you re-normalise refs instead of re-deriving them under time pressure.
- **Failed reviewer** = timed out, failed, or no report: retry ONCE; if it fails again, record "not run" — never count it as a reviewer with zero findings. A report file that exists but is zero bytes is also "not run"; check size, not existence. An exit code is never status: a report whose text is a CLI error string, or that opens with "NOT RUN", is not a review regardless of its byte count — key per-lane status on the report's *content* (a severity keyword in a non-error document), never on process exit or progress-bookkeeping counters. A progress record that writes `findings: 0` for an error report manufactures a false clean round; the merge script must read the reports themselves.
- **Inject the reviewed document, do not reference it.** A fresh-context child cannot resolve project-internal paths like "the Elephant's brainstorm document" — it pays its whole budget searching and returns "NOT RUN". Inline the document text verbatim at a placeholder (and verify the substitution landed: grep the brief for the literal placeholder before dispatch), or give one absolute path plus digest. The same for the reading list: absolute paths, and state explicitly that grounding files are allowed despite the "only your own brief" framing.
- **Fresh-context children need no session continuity.** Do not dispatch a goldfish with `--continue <name>`: existing-session resume retains its original creation policy and rejects model/provider/reasoning/max-turns overrides with a pre-inference policy error, so the lane dies before reading anything. Launch each lens as a brand-new one-shot session (no `--continue`), with a unique name only if the harness requires one.
- **Budget-lens self-reports beat empty dispatches.** When a lane returns "NOT RUN" with a reasoned account of what it verified (e.g. the packet was malformed, the placeholder was unsubstituted), that account is itself evidence about the harness — record it, fix the harness, retry the lens once. Do not relaunch blind into the same defect.
- Proposed files are not findings (an implementation plan lists files it will create; absence is not a defect). "Non-Existent References" applies only to items the doc says exist NOW. A plan listing files without marking each Create/Modify/Delete is one 🟡 Major, not per-path flags.
- **A design document's proposed gates are claims, and a good swarm reviews them before the design.** When the doc's remedy is "add gates X, Y, Z", expect lenses to test whether those gates would catch the defect they were built for — that is the most valuable work in the round, and it routinely finds they would not, because gates inferred from symptoms pass on the broken code. Before proposing any gate, name the mechanism it detects and check the failing instance would trip it. Three failures that look identical from outside need different checks: a capability registered-but-never-bound, one exported-but-never-called, and one defined-but-never-fired are three mechanisms, and one "has a call site" assertion is green on the first. A struct field, a test that exercises it, and a comment describing it are none of them a production call path — the test caller is the one that misleads most, since it satisfies a naive call-site grep.
- **Proposed gates become the release bar, so their structural side-effects are design decisions.** A gate that enumerates routes, tools, panes or modules also freezes the shape it enumerates. If the plan defers a refactor while adding such a gate, the gate quietly turns extraction of that shape into a build failure after the spec ships. Say so in the plan, or shape the check so future extraction does not trip it.
- **A plan row that offers alternatives is not a plan row.** `wire it or delete it`, `serve it through X or make the client call Y` hands an implementer the decision the doc existed to make, and what ships becomes unrecoverable from the document. Pick one and record what the other option costs.
- **Two model families can review one document as two independent rounds, and the divergence is the product.** Running the same six lenses through a second family (different CLI, different model) is not redundancy: agreement across families is defect, a lens only one family raised is a coverage gap, and a *contradiction* between them is signal a single-family round cannot produce. Keep the rounds in separate directories so neither overwrites the other. Mechanics, the severity-scale trap, and the single-coverage exception to refuse-a-partial-round: `references/swarm-dispatch-and-synthesis.md` §6.
- If the harness cannot spawn fresh-context subagents, STOP and tell the owner: an in-context review is not a goldfish review.
- **A goldfish can stall after "all evidence gathered".** The expensive failure is the last step: a lens announces it is writing the report, creates a directory, then idles with no further tool calls while the process still reports `running`. Detect it by mtime — compare `date -r task-N.log +%s` against now and treat multi-minute silence after an evidence-complete line as a stall, not as thinking. A lens that repeats the same "I have enough evidence, writing the report" line twice without producing a file is stalled with certainty; that repetition is the cheapest diagnostic there is, so grep the transcript for it before any other theory.
- **Steering only reaches a child that is still making tool calls.** A steer is queued as an append to the child's next tool RESULT, so a child frozen after announcing completion never receives it — you are writing into a stream with no more frames. Check that the transcript's last entry is a tool/result pair before steering; if it ends on an assistant message plus silence, the steer cannot land and the child must be `stop`ped. Steer the still-working child (exact absolute report path, one `write_file`, a line cap, the literal per-finding shape, an explicit ban on further investigation); stop the frozen one. Whether stopping discards evidence is decided by the *other* rounds, not by hope — when a second family already covers that lens, stopping a wedged child costs nothing.
- **Writing a brief is not dispatching it, and a empty lane is not progress.** After a run of setup work — staging trees, writing `LANE.md` files — it is easy to end a turn having produced only the briefs, then report the work as in flight. Before telling the owner a lane is running, prove it: `delegate_task action='list'` must show live children, and the lane's tree must contain authored source (not just `LANE.md`). The cheap check is `diff -rq --exclude=target <baseline> <lane> | grep '^Only'` — if every line names `LANE.md` and nothing else, no code exists. Report `N agents live` only from the subagent list, never from "I dispatched" in an earlier turn that may have ended before the call.
- **Results arrive asynchronously, so finish the turn.** Background children only deliver between turns; do not poll transcripts waiting. State the expected duration to the owner up front and let the completion message land.
- **Ask the owner what they want from a bare skill name.** A one-word or two-word owner message naming a skill ("egm-orchestration") is ambiguous between four intents: run a review on an existing doc, start Phase 1, draft a doc, or just explain the workflow. One `clarify` call with the four options (recommended one first) before spawning anything — guessing the wrong intent burns a swarm dispatch on a document nobody asked to review.
- Full dispatch-and-merge recipe — prompt template, the parser's tolerance rules, status/severity accounting, and the convergence gate: `references/swarm-dispatch-and-synthesis.md`.

## References

- Upstream repo: github.com/google/elephant-goldfish-model (Apache 2.0) — skills/, agents/, resources/document_standards/. Read the actual files before relying on details.
- Personas, standards, and finding contract: `references/goldfish-personas.md`.
- Applying EGM to a reference-parity port (capability inventories, deferred tool
  catalogs, behaviour-not-structure): `references/reference-parity-ports.md`.
- Dispatching and consolidating a swarm in practice: `references/swarm-dispatch-and-synthesis.md`.
- Rensin, "Elephants, Goldfish, and the New Golden Age of Software Engineering" (Medium).
