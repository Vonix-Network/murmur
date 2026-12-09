# Vision Model Inspection

## How vision routing works

There is **no separate `vision_model` config key**. Vision routing in Hermes follows this hierarchy:

1. **Native vision (primary):** If the active face model supports vision natively (e.g. `claude-sonnet-5`, `grok-4.5`), `vision_analyze` sends the image directly through the active model. No auxiliary is involved.
2. **Auxiliary fallback:** If the active face model lacks vision, Hermes falls back to `auxiliary.compression.provider` + `auxiliary.compression.model`. The same key serves both compression summarization and vision fallback — there is no distinct vision-auxiliary entry.

## Discovery commands

```bash
# Active face model
hermes status | grep Model

# Auxiliary fallback (also used for vision when face lacks it)
hermes config get auxiliary.compression.provider
hermes config get auxiliary.compression.model

# Structural inspect (non-credential keys only)
grep -A4 'auxiliary:' ~/.hermes/config.yaml
```

## Observed state (2026-07-25, default profile)

- Face: `claude-sonnet-5` via `g0i_claude` — native vision, routes directly.
- Auxiliary fallback: `xai/grok-4.5` via `routera_openai`.
- No `vision_model` key present in `~/.hermes/config.yaml`.

## Pitfall

Do not assume a dedicated vision config exists. Searching for `vision_model`, `vision:`, `analyze_image`, or `screenshot_model` in `config.yaml` returns nothing — these keys are not part of the Hermes config schema (as of 2026-07-25). Always check `auxiliary.compression.*` as the vision fallback model.

## Bulk vision QA on Routera (pricing-probed 2026-08-03)

When auditing many images (pet silhouettes, UI screenshots) via `routera_openai` `/chat/completions` + `image_url`:

| Model | $/MTok in/out | Use? |
|---|---|---|
| `google/gemma-4-31b-it` | **0.13 / 0.38** | Cheapest vision chat — **re-probe**; returned **empty** on 2026-08-03 pet QA |
| `qwen/qwen3.5-27b` | 0.195 / 1.56 | Fast but **unreliable judge** (false PASS on wrong species) — not sole authority |
| **`openai/gpt-5.6-luna`** | **0.2 / 1.2** | **Default bulk vision QA** — reliable JSON + strict fails |
| `xai/grok-4.5` | 3 / 15 | Face / exemplar spot-check only |
| `google/gemini-3.1-flash-image-preview` | gen endpoint | Image **generation**, not chat QA |

**Do not** pick Qwen "because cheap" for pass/fail species or UI acceptance. Prefer Luna; optionally double-check fails with face Grok. Domain recipe for pets: skill `vonix-cosmetic-pet-visual-quality` → `references/vision-qa-species-audit.md`.
