# Design-brief edge (`design_brief`)

**Always `advisory_only`.** Not a seat. Not a router. Not acceptance. Not effect authority.

Sol 2026-07-25:
- Bounded edge ACCEPT (msg `1530560299126493247`) — caps + advisory_only + author disqualification.
- Full **classification lock** ACCEPT under pin `pin-design-brief-classify-20260725-1` (Routera `openai/gpt-5.6-sol`, mutations_made false). Prior edge ACCEPT ≠ full setup ratification.

Owner lock (WeedMeister): briefs are **always advisory only**; **Grok-main Oro** classifies whether work is better done directly or by planning into another approved model.

## Doctrine fit

- Supreme law: risk routes · evidence accepts · Hermes owns state.
- **Oro alone** owns execution-path classification every turn. After any brief, Oro still chooses direct planner work vs plan→other-model.
- Workers/briefs **never self-select** the lane.
- Ordinary permitted R0–R2 planning stays **face-direct Grok**; correctness-sensitive implementation goes to Luna. Do not open Claude merely because a ~1h sticky cache window exists.
- Upstream eligibility wall: protected payload never reaches G0I.

## No new seat — edge only

```text
edge_kind: design_brief
pin: brief_id, version, author_model, intended_consumer,
     expires_at, independence_disqualifications
status: advisory_only=true  # mandatory
```

Hermes owns packet state, provenance, version, expiry, downstream references.

## Who advises vs who builds

| Role | Seat | When |
|---|---|---|
| Execution-path classifier | **Grok-main Oro face** | Every turn — never delegated to a brief |
| Default ideation | Grok-main face | Ordinary permitted R0–R2 planning |
| UI / visual advice | **Opus 5** (Routera; designated UI/`design_brief` author) | Novel UI / design system / visual remediation briefs |
| Correctness advice | **Luna only** (normal allowlist) | Algorithms, failure semantics, control-plane shape |
| Elevated check | Opus 5 | Also trigger-only elevated accept/structure — same model, role-separated by lineage |
| Independent eval of competing briefs | Sol | Commissioned compare only |
| Implement candidate | Luna subagent, Terra, Luna | Only path Oro classified; **Opus 5 author is disqualified from accepting/implementing that descendant lineage** |

**Owner lock (WeedMeister 2026-07-25):** designated UI brief author is **Opus 5**, not Opus 4.8. Opus 5 ≈ Opus 4.8 price — **never** pick 4.8 “to save tokens.” Opus 4.8 is not the default UI brief seat. Expanding *multiple simultaneous* ideators without disagreement still recreates prohibited committee; one Opus 5 brief is the normal UI lane.

### UI questioning method (preferred over ad-hoc polish burns)

When the owner wants better UI without burning elevated implementer tokens first:

1. **Inspect as-is** (live screenshot + source of the real components + theme tokens).
2. Write a capped `question_brief` that states **how it is done now** (layout, chrome, axes, interactions, known defects) and asks for **1–5 concrete decisions**.
3. Dispatch **`anthropic/claude-opus-5` via `routera_claude`** one-shot (`--max-turns 1`, no tools, advisory_only). **Do not** default to Opus 4.8.
4. Oro classifies build path after the answer. Prefer Luna / Luna subagent for R2 non-sensitive UI implementation; Opus 5 brief author is **disqualified** from accepting/implementing that lineage.
5. If a stale skill/doc still says “Opus 4.8 UI brief,” treat it as wrong — owner lock wins; patch the skill in-session.

**Incident 2026-07-25:** routing a Venary analytics UI brief to Opus 4.8 “to save tokens” wasted a call; owner corrected to Opus 5. Same sticker band — false economy.

## Triggers (explicit)

- Material design ambiguity with several plausible solutions
- Novel UI/interaction needing a coherent visual system
- Correctness-sensitive design needing explicit invariants
- Expected implementation rework costs more than one bounded ideation call

No design-by-committee unless documented disagreement or elevated-risk trigger.

## Packet caps (hard)

| Packet | Cap |
|---|---|
| `question_brief` whole | ≤ 600 tokens |
| `design_answer` whole | ≤ 900 tokens (target 500–700) |
| Snippets | ≤ 2; each ≤ 12 lines and ≤ 160 tokens |
| Colors | ≤ 8 (UI only) |
| Design tokens | ≤ 16 |

**Never in answer:** production-ready files, full components, patches, migrations, deploy instructions, acceptance verdict, effect authorization, routing/lane choice, secrets on G0I.

### Forbid brief entirely when

- Purpose is routing or acceptance
- Would carry ineligible protected data
- Would contain patches / full components / deploy steps
- Author disqualification would leave no eligible acceptor

### `question_brief` fields

```text
brief_id, version, created_at, expires_at, owner="Hermes", routed_by,
data_class, risk_class (R0|R1|R2|R3+), allowed_models, intended_consumer,
question (<=80 words), desired_decisions (1–5), context_facts (<=8),
constraints (<=10), existing_conventions (<=8), forbidden_actions,
acceptance_route, requested_sections, output_cap_tokens (<=900)
```

### `design_answer` fields

```text
brief_id, brief_version, author_model, advisory_only=true,
recommendation (<=120 words), rationale (3–6), alternatives (1–2),
colors[], design_tokens[], short_snippets[],
invariants, constraints, anti_patterns (3–8), implementation_notes (<=8),
assumptions, unresolved_questions (<=4), verification_hints (<=6; not acceptance),
valid_until, invalidation_conditions,
provenance: { thread_id, preceding_candidate_roles, independence_disqualifications }
```

## Cache / sticky Claude

1. Face-direct Grok for routine permitted planning — do not invoke Claude just to exploit cache.
2. One-shot Claude when the packet completes without iterative discovery.
3. Sticky Claude only: same brief, stable prefix, permitted data, refinements expected within ~1h TTL.
4. Material change to brief / risk / data-class / consumer / constraints → new version or thread.
5. Cache reuse is economic, **not** independence. Author remains provenance-linked.
6. Do not prolong a thread to “protect” cache.

## Independence

- Author of a design_brief is disqualified from accepting that **descendant lineage** (not merely the artifact).
- same-family face review of Luna subagent is **same-family** — never call it independent; use Sol when independence is required.
- Brief never equals acceptance, effect approval, or self-accept permission.

## Fail-closed

1. Answer >900 tok, full production code, or patch/file → reject; re-request bounded schema.
2. Missing or G0I-incompatible data-class → do not route through logged face.
3. Missing author / implementer / acceptor provenance → cannot advance to acceptance.
4. Expired, version mismatch, or invalidation → stop implementer until refresh or retire.
5. Multiple ideators without documented disagreement / elevated trigger → use one.
6. Implementer needs substantial invention beyond brief → bounded clarification; no silent scope expand.
7. Face relaying repeated aesthetic turns / micromanaging build → collapse to direct work or one specialist call.
8. Brief treated as execution-path choice → reject; Oro classifies.
9. After a defined sample, if rework / defect escape / premium tokens do not improve → disable lane by default.

## Public doctrine

Live share host (owner-pinned): `https://share.vonix.network/orchestration_flow.html` + `orchestration_plan.md`.
When editing those artifacts: single active doctrine only — no leftover Luna-main-as-planner or Opus-5-as-face sections marked active alongside Grok-main lock.

## Related

- Face-self vs orchestrate: `references/grok-face-direct-vs-orchestrate.md` (historical only)
- Parent acceptance machine: `evidence-gated-agent-orchestration`
- Cost/cache: `references/cost-doctrine.md`

## Historical Grok-after-Opus protocol (superseded 2026-08-06)

After a UI `design_answer`, Hermes **must** materialize a durable scheme pack per `references/ui-scheme-pack-contract.md`.

Rules:

1. **Oro reclassifies** after every brief — briefs never choose the implementer.
2. Default R2 non-sensitive UI implementer with a valid pack: **Luna / Luna subagent** after Grok planning.
3. Luna consumes an **exact pinned scheme-pack digest**; may not silently alter the pack.
4. **Drift gate** (compliance only): `pass|fail|indeterminate` on palette/spacing/type/duplication/invariants/screenshot focuses. Fail/indeterminate → Oro. Opus re-call only for genuine design judgment or system expansion — not token nits.
5. **Sol is not routine visual QA.** Sol remains risk-triggered independent verify or explicitly commissioned compare.
6. Opus brief author remains **disqualified** from implementing or accepting that descendant lineage.
7. Invalidation: brief version, risk, data-class, consumer, source digests, or scheme content change → stop implementer until refresh.

### Preferred triggers after scheme exists

| Work | Opus? | Implementer |
|---|---|---|
| Greenfield design system / original CSS scheme | Yes — brief | Luna subagent after pack |
| Major visual remediation (incoherent surface) | Yes — diagnosis brief | Luna / classified builder |
| Novel component inside existing system | Only if novel | Luna |
| Page extension of existing system | **No** | Luna subagent + pack |
| Token/spacing/color micro-polish | **No** | Luna vs pack |
| Vague “make it prettier” | **Refuse** until scoped defects | — |
| Milestone perceptual review | Batched Opus review | Luna applies |

## Claude Code modes (Opus / Claude workers)

| Mode | Allowed | Caps / gates |
|---|---|---|
| **Advisory** | No writes/tools; one-shot or sticky within TTL | Normal brief caps; `advisory_only`; author disqualification |
| **Candidate implementation** | File writes only after **Oro classification** | Only if this Opus instance **did not** author the controlling brief/pack for the lineage; label all writes **candidate**; parent re-runs gates; Sol when R3+/independence requires cross-family |

Claude Code is **not** acceptance, not effect authority, and not a bypass of Hermes state ownership. Long iterative design-system **authorship** prefers Claude Code advisory/candidate with lean prefix; bounded one-shot briefs may stay on Hermes face routing.

## Related (extended)

- Scheme pack + drift gate: `references/ui-scheme-pack-contract.md`

