# Grok 4.6 task economics and route selection

Reviewed 2026-08-13. Session-specific reference: re-probe exact model IDs, endpoint/API mode, context, entitlement, multiplier, and ledger economics before reuse. Route economics are evidence about a route, not universal capability or authority.

## Decision rule

Choose the cheapest route already proven to clear the task's quality floor. Compare **cost per independently accepted candidate**, not raw answer price, vendor leaderboard rank, or worker prose. Include deterministic-gate pass rate, retries/rework, escaped defects, latency, cache-read/cache-write costs, and final artifact quality.

## Task fit

- **Authenticated Grok Build CLI `grok-4.6`:** broad candidate-worker and advisory lane for eligible non-sensitive R0–R2 implementation, research, UI, testing, long-running work, exploratory application work, visual/interactive first passes, and knowledge-work synthesis. It may also produce explicitly bounded sanitized R3 candidates when an approved state owner, task-specific data boundary, parent-owned gates, and fresh route proof are present. It never receives protected payloads, classifies protected data, accepts its own candidate, verifies its own lineage, or authorizes effects.
- **Terra:** typed/schema-bound, broader R0–R2, and explicitly bounded sanitized R3 candidate lane when the exact route is fit and proven, the state owner and data boundary are explicit, and parent-owned gates are executable. Terra never receives protected payloads, accepts its own candidate, verifies its own lineage, replaces an independent verifier, or authorizes effects.
- Direct authenticated Grok Build, Routera Grok, and Routera Terra are distinct routes. A Routera catalog row or multiplier does not prove direct CLI availability, entitlement, tool compatibility, quality, or authority.
- Both Grok Build and Terra remain candidate/advisory lanes. Luna integrates candidates and runs parent gates; Sol or a named independent human verifies the exact candidate whenever the risk contract requires independent verification.

Grok 4.6 and Terra are not substitutes for:

- Sol's read-only independent exact-candidate R3/R4 verification;
- Opus 5's trigger-only elevated structure/design/arbitration review;
- Sonnet-class risk/data classification or protected-data route ownership;
- Luna's owner-facing coordination, integration, or approved same-contract fallback when a worker route is unavailable, ineligible, or contractually insufficient.

## Routera economics observed 2026-08-13

| Route | Displayed multiplier | Catalog context | Role note |
|---|---:|---:|---|
| GPT-5.6 Luna | 0.04x | 1.05M | dated Routera observation; coordination/fallback role |
| Grok 4.6T | 0.3x | 0.26M | dated Routera observation only; not authenticated Grok Build CLI economics |
| GPT-5.6 Terra | 0.4x | 1.05M | dated Routera observation; typed/schema-bound, broader R0–R2, or explicitly bounded sanitized R3 candidate lane under a state owner |
| GPT-5.6 SolT | 1x | 1.05M | independent verification |
| Claude Opus 5T | 1x | 1.00M | elevated design/structure review |

These are Routera catalog multipliers applied after cache pricing, not realized billing receipts. The displayed Grok 4.6T premium is justified only when the separately proven route reduces rework or materially improves the accepted final artifact. Do not transfer Routera economics to Grok Build CLI or infer a capability/authority ranking from price.

## Workflow patterns

```text
Broad eligible non-sensitive plan/research/UI/tests:
  Authenticated Grok Build 4.6 candidate -> parent source-check/read-back and deterministic gates

Typed/schema-bound or broader eligible R0–R2 work:
  Terra candidate -> parent invariant checks and deterministic gates

Explicitly bounded sanitized R3 candidate:
  Approved Sonnet/state-owner classification -> Grok Build or Terra by task fit
  -> fresh parent gates -> Sol or named independent human verification when required

Correctness-sensitive or same-contract fallback implementation:
  Luna candidate -> deterministic gates -> independent verification when required

R4, protected-data, security, or production work:
  Classify and establish the approved state-owner/data boundary first
  -> use only an explicitly authorized sanitized candidate contract, if one exists
  -> fresh gates -> independent exact-candidate verification -> separate owner effect authority

Elevated visual/structural ambiguity:
  Opus 5 advisory review -> Luna/Grok/Terra candidate by the approved task envelope
  -> independent verification when required
```

A security, production, or R4 label does not itself authorize Terra or Grok. The candidate brief must state the sanitized data boundary, allowed tools, exact task scope, state owner, gates, verifier, and forbidden effects. If any required route, classifier, state owner, gate, or verifier is unavailable, stop rather than substitute silently.

Do not change persistent selectors from this reference alone. Catalog visibility and a tiny transport probe do not prove Hermes activation, full tool compatibility, context support, entitlement durability, or quality.
