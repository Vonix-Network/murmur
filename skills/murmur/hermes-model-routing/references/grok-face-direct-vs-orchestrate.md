# Superseded historical reference — Grok 4.5 face mechanics

**Historical note only. Superseded on 2026-08-08 by the Grok-main planner/delegator topology. Do not use this file for current routing, cost, face, or orchestrator decisions. Current authority: the loaded `hermes-model-routing/SKILL.md`.**

Historical mechanics retained only for audit context. The current owner-facing face is Routera Luna; this file is not active routing guidance.

## Oro classifies every turn

| Path | Meaning |
|---|---|
| **Face-self** | Historical Grok 4.5 did small/in-context work directly |
| **CLI worker (preferred when optimal)** | Actual Claude Code / Codex / SuperGrok GrokBuild process; **continue/resume** warm sessions |
| **Plan → other model** | Specialist / elevated / verify lane after classification |

**Default bias:** face-self for tiny in-context R0–R2; **CLI delegation when optimal** (multi-file, multi-turn, specialist floor, context flood, parallel ownership). Prefer **resume/continue** over cold boots.  
Workers and `design_brief` packets **do not self-select** the lane.

Two different “classify” jobs — do not merge:

| Job | Owner |
|---|---|
| Execution-path (direct planner vs other model) | **Grok-main Oro** |
| R3 data-class pin (roots/schema/deny) | **Sonnet 4.6** elevated — never the orchestrator |

## Default: do it on the face

**Luna does the work directly** when all hold:

- Non-sensitive (G0I / logged route OK) — **upstream wall already cleared**
- R0–R2 (or clear R2-shaped reversible local/git-safe work)
- Quality bar is normal shipping work, not “frontier / money / auth”
- Edit is small–medium **or** already in context (no need for a fresh worker window)
- Deterministic gate exists or is cheap to run (test, lint, read-back, HTTP probe)

Then: **implement → gate → done.** For bulk under a clear brief prefer **CLI** (Luna subagent or Routera specialist CLI). No Opus. No Sol. No design_brief required for normal R2.

Measured: Historical Grok benchmark on SWE-Verified 15m–1h band (vals.ai 2026-07-22); full-fleet sticker mix ~**$799** if all Grok vs ~**$7,993** Opus. Cold multi-agent burns cache-write + brief + candidate + verifier — **warm CLI continue amortizes that**.

## Only classify carefully when orchestration might change

| Signal | Action |
|---|---|
| Secrets / protected prod / private sessions | **Stop before G0I** (upstream wall) → elevated route (`E-SENSITIVE-ROUTE` if unclear) |
| R3+ (auth, RLS, billing, migration w/ data, prod config, external write) | Oro classifies → Sonnet 4.6 data-class pin → **Routera Luna/Terra CLI** build + split verify |
| R4 / effect (deploy, publish, creds, billing enable, destroy) | Human pin; Sol as needed |
| Multi-file / multi-turn / context-flood implementation | **CLI worker** (not face micro-edits); **resume/continue** same session for follow-ons |
| Huge bulk greenfield under a clear brief | **Luna subagent** candidate (still not Opus by default); continue waves |
| Need independent acceptance (security R3, R4, board fight, same-family builder) | **Sol via Codex CLI** (risk-triggered) |
| Hard structure/risk arbitration after gates | **Opus 5** trigger-only elevated accept — not standing face |
| Ambiguity that changes risk or data class | Classify first; never waive down |
- Optional design advice | Bounded `design_brief` (**always advisory_only**); Luna still classifies after any brief |

**Fable 5: never** (owner).

## Upstream eligibility wall

A logged model cannot safely inspect a payload to decide whether that payload was eligible to be logged.  
**Block or sanitize protected content before any request reaches G0I.** Escalate-after-disclosure is too late.

## Anti-patterns

- Spawning Opus/Sol because the task “feels important” while still R2 non-sensitive
- Using multi-agent orchestration for a 20-line fix already in context
- **Cold-restarting a CLI** for the next wave of the same lineage instead of `--continue` / `resume`
- Doing multi-file bulk **inline on the face** when a CLI worker would isolate context better
- Substituting Hermes `delegate_task` role-play for an actual CLI when the owner/path wants Claude Code / Codex / GrokBuild
- Treating the historical Grok face as current so every path escalates “to be safe”
- Letting a design_brief choose the lane or “accept” work
- Calling same-family face review of GrokBuild “independent”
- Putting current orchestration policy in MEMORY.md (use this reference + skill pointer)
- Leaving two conflicting “active” doctrines in public plan/flow docs (Opus-face opening + Grok-face appendix)

## Token/speed note

Keep this file in `references/` — **not** always-resident memory. Skill body holds a short pointer only.

## Related

- design_brief contract: `references/design-brief-lane.md`
- Public doctrine: `share.vonix.network/orchestration_flow.html` + `orchestration_plan.md`
