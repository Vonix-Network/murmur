# Live vs doctrine topology — 2026-08-13

Owner decision: **Luna is Hermes's conversation/orchestration model; authenticated Grok Build CLI exact `grok-4.6` is the primary worker for all main and nearly all eligible substantive non-sensitive builds/work after fresh route proof. Very small, low-risk, clearly scoped edits Luna can safely handle remain direct Hermes work.** Always split planner/orchestrator, builder, verifier, classifier, and effect authority.

## Probe live first (structural only)

```bash
hermes status | head -40
hermes fallback list
# config: model.default / model.provider / fallback_providers only — never print keys
```

## Layers (never conflate)

| Layer | Source of truth | Active rule |
|---|---|---|
| **Live runtime** | `hermes status`, `config.yaml` model + delegation + fallback_providers | Luna remains Hermes face/orchestrator; Grok 4.6 is the separate authenticated Grok Build CLI worker route |
| **Doctrine** | Sol-reviewed optimal roles + owner corrections | Grok 4.6 primary for all main eligible substantive non-sensitive builds; Luna coordinates/integrates and handles very small direct edits; Sol verifies when triggered |
| **Provider inventory defaults** | `providers.*.default_model` | Availability ≠ face authority; exact Grok route requires fresh proof |

## Main role map

| Model / route | Stage | Active rule |
|---|---|---|
| Luna `openai/gpt-5.6-luna` / `routera_codex` | conversation/orchestration | Hermes face; confirms fit/risk/data class, delegates, integrates, coordinates gates, presents owner checkpoints |
| Grok Build CLI `grok-4.6` | primary worker | All main and nearly all substantive non-sensitive builds/work after fresh authenticated route proof; very small, low-risk, clearly scoped edits remain direct Hermes work; candidate-only |
| Terra | typed build | Narrow schema-bound candidate lane |
| Sonnet-class | classify/taint | Escalate-only authority; never builds what it pinned |
| Opus 5 | elevated review | Triggered Claude Code / Routera Claude review only |
| Sol `openai/gpt-5.6-sol` | verify | Read-only, candidate-pinned independent verifier |

## Route rules

- Grok Build receives only non-sensitive or sanitized non-sensitive packets, unconditionally.
- If Grok proof fails, use same-contract Luna/native fallback or stop; never silently change the Hermes conversation model.
- Weekly subscription use is demand-driven: real eligible work only; no fabricated tasks, meaningless loops, destructive churn, sensitive disclosure, skipped gates, or risk downgrade.

## Doc publish checklist

- [ ] Hero stats match live `hermes status` face/route
- [ ] Fallback chain matches `hermes fallback list`
- [ ] Decision section has LIVE NOW + doctrine rulings
- [ ] No stale Luna-as-default-builder or Grok-4.5-face claim
- [ ] No public publication without separate owner effect authority
