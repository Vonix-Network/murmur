# UI scheme-pack contract (Grok-after-Opus)

Sol verdict 2026-07-27 (`accept_with_required_patches`, Routera `openai/gpt-5.6-sol`, mutations_made false) on pin `pin-share-route-ui-20260727-1` ratified Opus reorchestration **direction** and required this contract before claiming Hermes is set up properly.

## Purpose

Durable **design scheme artifacts** so Grok 4.5 / GrokBuild can **extend** an established UI without re-invoking Opus 5 on every delta — while preserving:
- Risk routes · evidence accepts · Hermes owns state
- `design_brief` always `advisory_only`
- Author of a brief **disqualified** from implementing/accepting that descendant lineage
- Sol remains **risk-triggered** (or explicitly commissioned) — **not** routine R2 visual QA

## Storage path (Hermes-owned)

```text
/root/.hermes/cache/orchestration/design-briefs/<brief_id>/v<brief_version>/scheme-pack.json
```

Also keep the capped `design_answer` sibling when present. Instances are cache/state — **not** a new model seat.

## Required schema (`scheme-pack.json`)

| Field | Rule |
|---|---|
| `schema_version` | e.g. `1.0.0` |
| `brief_id`, `brief_version` | exact parent brief identity |
| `owner` | `"Hermes"` |
| `author_model`, `author_provider` | e.g. `anthropic/claude-opus-5` / `routera_claude` |
| `advisory_only` | **must be true** |
| `data_class`, `risk_class` | as classified by Oro |
| `intended_consumer` | who may implement (usually Grok/GrokBuild) |
| `created_at`, `valid_until` / `expires_at` | ISO times |
| `source_digests` | digests of screenshots/source tokens inspected for the brief |
| `colors` | ≤ 8 **semantic** roles (not raw dump) |
| `design_tokens` | ≤ 16 semantic tokens |
| `invariants` | 5–10 must-hold rules |
| `anti_patterns` | 3–8 |
| `screenshot_contract` | entries with **three** review focuses each |
| `extension_example` | one bounded “how Grok may extend” example |
| `provenance` | thread/session ids, preceding roles, `independence_disqualifications` |
| `invalidation_conditions` | what forces re-brief / new version |
| `acceptance_route` | who may accept (never the brief author on this lineage) |
| `artifact_digest` | sha256 of canonical JSON body after write |

**Forbidden in pack:** secrets, full production components, patches, deploy instructions, acceptance verdicts, effect authority, routing/lane choice language that binds Oro.

## Grok-after-Opus handoff (Oro still classifies)

1. Opus (or Luna for correctness) produces capped `design_answer` → Hermes materializes `scheme-pack.json` with digest.
2. **Oro reclassifies** implementer after the brief (usually Luna / Luna subagent for R2 non-sensitive UI after Grok planning).
3. Implementer **must pin the exact scheme-pack digest** in the candidate work record.
4. Implementer may **not** silently alter the pack. Material scheme change → new brief version.
5. Version, risk, data-class, consumer, source digests, or scheme content change **invalidates** the handoff.
6. Opus brief author remains barred from implementing or accepting descendants of that pack.

## Drift gate (compliance — not acceptance, not Sol)

Run **before** re-calling Opus for “looks off” work on an existing scheme.

**Output:** `pass | fail | indeterminate` + scheme digest + evidence on:
- palette compliance
- spacing scale
- type scale
- component duplication / one-off chrome
- invariant violations
- screenshot-contract focuses

| Result | Next |
|---|---|
| `pass` | Continue Grok candidate → parent gates |
| `fail` / `indeterminate` | Return to **Oro**; recall Opus **only** for genuine design judgment, system expansion, or greenfield — not for token compliance |
| Independence required (R3+/same-family/effect) | **Sol** (risk-triggered or commissioned) — never “Sol as standing visual QA” — Sol is not routine visual QA |

Who may run the drift gate: Oro/Grok face, deterministic scripts, or a cheap non-author reviewer. **Not** a substitute for evidence acceptance.

## Batching (Opus UI cohort)

See `references/cost-doctrine.md` § Opus UI batching. Summary: batch **related** surfaces only; never delay blocking work solely for a daily batch; do not open Opus merely to exploit TTL; measure absolute cost before ratifying projected savings.

## Related

- `references/design-brief-lane.md`
- `references/cost-doctrine.md`
- Parent: `evidence-gated-agent-orchestration`
