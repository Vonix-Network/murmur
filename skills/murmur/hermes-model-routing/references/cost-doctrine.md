# Cost Doctrine

> Extracted from SKILL.md 2026-07-25 to cut always-loaded cache-write cost.
> Load via skill_view(name='hermes-model-routing', file_path='references/cost-doctrine.md').

## Cost-effective orchestration doctrine

**Measure our own workload before ratifying or defending any routing economics.** Sticker
price times imagined usage is not evidence. `/root/.hermes/state.db` records real per-model
token consumption — query it. Read `references/measuring-real-routing-economics.md` for the
exact queries, the dated measurements, the eligible-share trap, and reporting-honesty rules.

Measured 2026-07-25 on the real face workload (34,785 API calls): **96.3% of all input is
cache reads**, at **99,627 tokens of context replayed per call**. **First draft undercounted
total spend** by omitting cache writes. Corrected composition at Opus sticker:

| Component | Cost | Share |
|---|---|---|
| Cache **read** ($0.50/MTok) | $1,733 | 45.2% |
| Cache **write** ($6.25/MTok = **12.5×** read) | $940 | **24.5%** |
| Fresh input | $663 | 17.3% |
| Output | $495 | 12.9% |
| **Total** | **$3,830** | (not the $2,891 read-only figure) |

Cache is therefore **~70% of premium-face spend** when writes are counted. A token in an
always-loaded prefix is repriced at write cost on every invalidation. Trimming context 40%
saves ~33% and 60% saves ~50% — the *same order* as swapping the face, at zero risk or
data-class cost. A hit rate falling from 96.3% to 50% costs **~3.6×**, worse than any face
choice. **Context + skill-description hygiene is the first lever**, not a consolation prize.

Also measured: 96% of substantive sessions (98% of API calls) touch credential/auth/RLS/
billing/production material. A logged-route cheap face saves ~90% on only the ~2% of traffic
legally eligible for it. **Always quote a cheap-route saving against its eligible share**,
never against total spend.

### Default build shape: plan → build → check

Current owner topology is **direct authenticated Grok Build CLI-first** for substantive eligible non-sensitive implementation, using exact `grok-4.6` after fresh route proof. Very small, low-risk, clearly scoped edits remain direct Hermes work. Luna remains the owner-facing conversation/orchestration/integration lane and the approved same-contract fallback when direct Grok Build is unavailable or ineligible. Routera/G0I Grok is a distinct route, not an automatic fallback; it requires a separately pinned, owner-authorized contract and fresh proof. Never silently substitute a provider or mechanism. Risk, data class, and verifier independence still dominate.

| Stage | Owns | Default | Why |
|---|---|---|---|
| **Plan** | Risk, architecture, acceptance criteria, bounded brief | **Luna/orchestrator**; Sonnet classification when required; one optional elevated advisory only for genuine design ambiguity or explicit owner request | Risk and evidence gates remain separate from price |
| **Build** | Candidate implementation only | **Direct authenticated Grok Build CLI `grok-4.6`** for broad non-sensitive or sanitized R3 candidates; Terra for typed/schema-bound, broader R0–R2, or explicitly bounded sanitized R3 candidates; Luna/Codex as same-contract fallback | Candidate-only under a pinned brief; never self-accepts |
| **Check** | Re-run gates at pin; small fix; accept evidence | Parent + deterministic/package/runtime gates; one independent exact-artifact verifier when risk or the named contract requires it | Do not run Opus and Sol as a default pair; worker self-report ≠ acceptance |

Packaged JAR default: plan → build → parent gates → freeze the exact artifact → one independent exact-artifact verifier. A pre-build elevated advisory is an exception for genuine design ambiguity or explicit owner request, not a routine second review. Any material candidate change creates a successor and requires fresh gates plus one fresh verifier.

### Review-chain budget

- One independent verifier is the default for a frozen candidate when the risk/acceptance contract requires review.
- Do not run Opus + Sol, Sol + Terra, or repeated premium reviews by default.
- Add a second reviewer only for an explicit owner request, named lane contract, concrete verifier conflict, or high-impact security/production dispute.
- A provider error, timeout, or incomplete verdict is `BLOCKED`; it is not permission to fan out to unapproved reviewers or waive the gate.
- Terra XHigh is the preferred eligible ordinary R3/static verifier route when live-proven. Sol remains contract-triggered, not habitual.

Capability notes: price evidence is separate from capability evidence. Direct authenticated Grok Build CLI `grok-4.6` is the preferred broad eligible implementation/research/review builder and may handle sanitized R3 candidates under a state owner; Terra handles typed/schema-bound, broader R0–R2, and explicitly bounded sanitized R3 candidates; Luna is owner-facing orchestration/integration and same-contract fallback; Routera Grok is not the direct CLI; Opus 5 is elevated structure review; Sol is read-only independent verifier; **Fable 5 never** (owner ban).

Public doctrine showpiece (when live): `https://share.vonix.network/orchestration_flow.html`
§ pipeline + measured economics.

Savings levers, in order:

1. **Cache before you downgrade.** Count **writes and reads**. Opus cache read $0.50/MTok vs write **$6.25/MTok** when elevated is invoked. Front-load stable context; never reorder the prefix mid-session. Move situational skill bulk to `references/`; trim always-resident descriptions carefully (see `skill-cache-cost-optimization`).
2. **Use direct authenticated Grok Build CLI first for substantive eligible implementation.** Keep very small, low-risk, clearly scoped edits in Hermes; keep Luna as orchestration/integration and the approved same-contract fallback. Do not use Routera/G0I Grok automatically; an owner-authorized exception requires its own route pin, fresh proof, and independent checks.
3. **Keep elevated models out of bulk token work.** Grok plans; spawn only when spawn is worth it. Push haystacks to `execute_code`, tools, or Luna subagent/Terra/Luna; return *reduced* results.
4. **Direct authenticated SuperGrok/Grok Build CLI exact `grok-4.6` is the default substantive eligible R0–R2 implementation lane.** Very small, low-risk, clearly scoped edits stay direct in Hermes. Use Luna/Codex only as a same-contract fallback for substantive work when the direct route is unavailable; promote to Sonnet/Opus/Sol when capability, risk, secrets, bulk window, or independence demands it. The owner normally specifies Opus when wanted; reserve Opus 5 for top-level UI/design work unless explicitly requested or independently required by risk. Prefer Sol over Opus for independent verification when both are otherwise available at comparable cost, because Sol's lower cache-write profile avoids Opus cache-write expense.
5. **Delegate with narrow briefs, not context dumps.** A bloated brief bills the parent twice.
6. **Never trade sensitivity for price.** Data class and verifier independence are not economic variables.
7. **Prove cheaper rungs on pinned cases before promoting them.** Track credits, cache hit rate, retries, gate failures, escaped defects — not sticker alone.
8. **Fable 5 never.** Owner ban. Archival scores only (95.0% vs Opus 97.0% SWE-Verified, vals.ai 2026-07-22); self-downgrades on cyber/bio.
9. **Benchmark boards disagree — reconcile before acting.** Never re-route on a single leaderboard row; cite harness + date.

## Opus UI batching and short-session write tax (Sol 2026-07-27)

Measured Hermes `state.db` (2026-07-27): `anthropic/claude-opus-5` short sessions (≤3 API calls) show **~58% cache-write share**; long sessions amortize to **~3–4% write / ~93% read**. Primary lever for the **already-justified short-session Opus UI cohort** is **session shape** (batch related taste work), not removing Opus from UI authorship.

Global fleet lever remains **context/prefix hygiene first** (this document § savings levers). Batching does **not** replace that.

### Batching rules

1. Batch only **related** surfaces with compatible risk, data class, intended consumer, and stable prefix.
2. Preserve **separate** `brief_id` / version / lineage per decision surface even when batched in one sticky session.
3. **Never** delay blocking owner work solely to wait for a daily batch window.
4. Do **not** invoke Opus merely to exploit `prompt_caching.cache_ttl` (currently **1h**).
5. Before ratifying projected savings (e.g. “58% → 4%”), measure: absolute cost, write tokens **per accepted artifact**, latency, rework, and defect escape.
6. Preserve justified **bounded one-shot** briefs when a single decision is enough.
7. Prefer **Claude Code** for long iterative design-system authorship; prefer Hermes one-shot for capped advisory packets.
8. After scheme pack exists, **Luna extends** — do not reopen Opus for page extension / token polish (see `references/ui-scheme-pack-contract.md`).

### Config note

`prompt_caching.cache_ttl: 1h` is the approved sticky window for same-brief refinements (aligned with design-brief sticky rules). Do not lower to 5m without measuring Discord idle rewrite cost.

