# Vonix Provider Map

## Trust map

| Route | Approved use | Prohibited use |
|---|---|---|
| Routera/G0I Grok | **Not an automatic current Grok Build fallback**; retain only for a separately owner-authorized, freshly proven route | Protected payloads, silent substitution, risk downgrade, sole R3/R4 ownership, acceptance, independent verification, effects |
| Authenticated Grok Build CLI | **Current broad non-sensitive candidate-worker and advisory route, plus explicitly bounded sanitized R3 candidates under a state owner**; subscription/default first, then the exact model ID returned by live CLI discovery (currently preferred `grok-4.6`) | Hermes face, protected payloads, sole R3/R4 owner/verifier, acceptance, effects, silent fallback |
| Routera Claude Sonnet 4.6 | **Default** Claude mid-rung + R3 data-class pin (sensitive-eligible) | Unverified model/route claims |
| G0I Claude Sonnet 4.6 | Last-resort only if no good Routera Claude fit | Sensitive payloads; routine non-sensitive default |
| G0I Claude Sonnet 5 | **No-fit exception only** — non-sensitive polish when Sonnet 5 quality required and Routera has no Sonnet 5 | Sensitive payloads; routine default while treated as “cheaper” |
| Routera Terra/Luna | **Typed/schema-bound, broader R0–R2, or explicitly bounded sanitized R3 Terra candidate; Luna coordination/correctness-sensitive fallback only when the active contract selects it** | Direct Grok eligible non-sensitive worker default; silent substitution; acceptance, independent verification, or effect authority |
| Routera Sol | **Default** read-only Sol; required for sensitive/large calls | Implementation/effect authority |
| G0I Sol / G0I Codex | Recorded last-resort when Routera down **or** no good Routera model fits | Routine non-sensitive default; sensitive/large use |

G0I, Routera, and SuperGrok are separate providers/plans. Do not infer one route's models, credentials, trust, API mode, cost, or availability from another. G0I logs requests.

## API mode mapping (BINDING — owner-confirmed 2026-07-21)

Each Routera provider speaks exactly one API mode/endpoint. Claude models only speak `/messages`, so they **must** route through `routera_claude` (or `g0i_claude`). Mixing modes causes silent failures.

| Provider | API Mode | Endpoint | Compatible models |
|---|---|---|---|
| `routera_claude` | `anthropic_messages` | `/messages` | Claude Opus, Sonnet, Fable — **all Claude models** |
| `routera_codex` | `codex_responses` | `/responses` | OpenAI Codex (Terra/Luna/Sol) |
| `routera_openai` | `chat_completions` | `/chat/completions` | Explicitly approved OpenAI-compatible reference lanes |
| `g0i_claude` | `anthropic_messages` | `/messages` | Claude models (non-sensitive only) |
| `g0i_openai` | `chat_completions` | `/chat/completions` | Historical non-sensitive reference lanes |
| `g0i_codex` | `codex_responses` | `/responses` | OpenAI Codex (non-sensitive only) |

**Never route Claude through `routera_openai` or `routera_codex`** — they use `/chat/completions` and `/responses` respectively, which Claude does not speak.

### Model availability per provider (as of 2026-07-21)

- **Fable 5**: NOT available on G0I (cut off). Use `routera_claude` only.
- **Opus 4.8**: Available on both G0I (`g0i_claude`) and Routera (`routera_claude`). G0I price dropped significantly.
- **Sonnet 5**: Available on G0I (`g0i_claude`).

### Provider name format

Use underscored names (`routera_claude`, `g0i_claude`) not `custom:routera_claude`. The `custom:` prefix form triggers a doctor warning. Hermes recognizes both underscored and hyphenated forms (`routera_claude` / `custom:routera-claude`), but the underscored form without `custom:` prefix is canonical.

## Routera model IDs

- Terra: `openai/gpt-5.6-terra`
- Luna: `openai/gpt-5.6-luna`
- Sol: `openai/gpt-5.6-sol`

Use `/tmp/run-codex-routera.py` with `-c model_provider=routera`. The wrapper supplies the configured credential without putting it in the prompt or command text. Never print or persist the credential.

## Sol identity

Sol is a read-only verifier invoked through Codex CLI. **Default to Routera** under the owner 2026-07-27 Routera-only worker rule. Use G0I only as a recorded last-resort when Routera is down **or** no good Routera model fits the task. There is no approved `sol chat` or Hermes Sol-profile path. `delegate_task` is not Sol and prompt role-play does not select a model.

## Preflight

Before any sensitive route:

1. classify data and risk;
2. bypass any non-approved/logged session before protected content is injected;
3. verify route approval without reading credential values;
4. pin model ID, provider, read/write authority, and allowed paths;
5. refuse or sanitize sensitive context if the intended route logs requests;
6. capture only non-secret evidence.

## Historical provider observation

Routera OpenAI/G0I Grok and Grok Build are separate providers/plans. Under the current owner policy, eligible Grok worker work uses authenticated Grok Build CLI only; direct Routera/G0I Grok is not an automatic fallback. Re-verify the live Hermes face separately after model changes.
