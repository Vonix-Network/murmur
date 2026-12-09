# Codex Routera Responses schema compatibility

Use this reference when a Codex Terra/Sol/Luna route probe succeeds but a substantive `codex exec` request returns a provider `502` or no durable output.

## Observed live compatibility rule

In the verified Codex CLI `0.144.5` setup, the configured Routera Codex providers use the OpenAI Responses API at `/v1`. Normal non-sensitive requests succeeded for both:

- `openai/gpt-5.6-terra` with `-c model_provider=routera` and `model_reasoning_effort=xhigh`;
- `openai/gpt-5.6-sol` with `-c model_provider=routera` and `model_reasoning_effort=xhigh`.

The same route returned `502 Bad Gateway` when `--output-schema` was added, including for a tiny JSON probe. Treat this as a client/provider schema-enforcement compatibility issue observed for that route/version—not as proof of missing model entitlement or a dead Routera route.

## Correct diagnostic sequence

1. Freeze or revalidate the exact candidate before retrying.
2. Run a tiny fixed-marker probe with the exact model, provider, sandbox, and reasoning setting.
3. If the marker passes but the substantive request fails, remove wrapper-only variables one at a time. First remove `--output-schema`; retain the read-only boundary and exact model/provider.
4. Keep `-o/--output-last-message` as the single parent-owned capture path and require JSON in the prompt. Validate the complete JSON parent-side against the schema.
5. Record transcript header `model:`, `provider:`, reasoning effort, API mode when available, exit status, output path, and exact error class.
6. Only reintroduce schema enforcement after a fresh route-specific probe proves it works for the exact model/provider/API mode.

## Known-good review shape

```bash
codex exec \
  -m openai/gpt-5.6-terra \
  -c model_provider=routera \
  -c model_reasoning_effort=xhigh \
  -s read-only \
  --skip-git-repo-check --ephemeral --color never \
  -C /absolute/candidate \
  -o /absolute/parent-owned-verdict.json \
  < /absolute/prompt-with-json-contract.md
```

For Sol, replace only the exact model ID with `openai/gpt-5.6-sol`; preserve the independent read-only role and candidate pin. A successful marker is transport evidence only. A complete candidate-pinned JSON verdict is still recommendation evidence, not Hermes acceptance or owner effect authority.

## Failure classification

- marker failure: route/probe blocker;
- marker pass + schema-only `502`: schema-enforcement compatibility issue; rerun without schema;
- normal request `502`, timeout, reconnect exhaustion, missing/partial output: no verdict;
- complete JSON with exact candidate identity: usable verifier evidence subject to parent read-back and all acceptance gates.

Do not expose credentials or replace the exact model with a different model merely to bypass a provider/API-mode incompatibility.
