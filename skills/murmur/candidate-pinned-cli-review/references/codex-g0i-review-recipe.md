# Codex G0I and Routera review recipes

Use a secret-free workspace and read the provider key from its configured auth path without printing it.

## Fresh-session parity rule

If the owner reports that plain `codex` works, reproduce the default route first with no provider override and inspect the startup banner. Record the Codex CLI version, model, provider, sandbox, and reasoning effort. Do not diagnose a provider balance/entitlement issue until the exact working client route and version have been tested.

## Routera Terra recipe — verified 2026-08-26

The successful VonixGuardian review used Codex `0.149.1`, prompt-contained JSON, and no CLI `--output-schema` enforcement:

```bash
codex exec -m openai/gpt-5.6-terra \
  -c model_reasoning_effort=xhigh \
  -s read-only \
  --skip-git-repo-check \
  --ephemeral \
  -C /absolute/candidate \
  -o /absolute/verdict.json \
  - < /absolute/review-brief.md > /absolute/review.log 2>&1
```

The review brief MUST contain the full JSON contract and exact candidate pin. Use `-o` as the tested output flag. Do not add `--output-schema` to a long Routera review by default; first prove that schema enforcement works with a bounded route probe. A prompt-only JSON contract is the known-good fallback.

Expected transcript header:

```text
model: openai/gpt-5.6-terra
provider: routera
sandbox: read-only
reasoning effort: xhigh
```

## Probe

```bash
printf '%s\n' 'Reply with exactly ROUTE_OK and nothing else.' | \
codex exec --ephemeral --skip-git-repo-check --color never \
  --sandbox read-only --model gpt-5.6-terra \
  --config model_provider=g0i_codex \
  --config model_reasoning_effort=xhigh \
  -C /absolute/candidate -o /absolute/probe.out -
```

For `g0i_codex`, use `gpt-5.6-terra` rather than `openai/gpt-5.6-terra`; the latter can return a provider 404. Confirm the transcript header contains the exact model, provider, read-only sandbox, and xhigh reasoning.

## Review

Use a distinct output and transcript path for each attempt. Put the JSON contract in the prompt. Require verdict, checks, findings, unavailable evidence, mutations, and effects. Do not use process completion or transcript size as proof.

After completion, parse the output file and compare the candidate/artifact hash with the pre-review hash. If any source, test, build, dependency, or packaging metadata changed during review, discard the result and rerun.

A verifier ACCEPT with blocked runtime execution remains advisory static acceptance; report the unavailable runtime gate and keep live behavior unaccepted.
