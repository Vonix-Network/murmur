# Direct Codex route diagnostics

Use this reference when a candidate-pinned Sol invocation through a wrapper or explicit provider alias fails, when the owner requests default-first route order, or when direct Codex works while an override does not.

## Owner-approved route order

For exact SOL work, keep the model fixed at `openai/gpt-5.6-sol` and preserve the read-only/candidate pin. First run the real Codex CLI with `model_provider` omitted and record the transcript header's provider. If the default route fails, reconnects, times out, or returns no complete durable verdict, inspect output/process state and retry the same frozen candidate with the Hermes provider override `model_provider=routera_codex`. Never expose endpoint/API-key values. A marker pass is transport evidence only; a complete candidate-pinned durable verdict is still required.

## Contract

This is a diagnostic route comparison, not an automatic verifier substitution. Preserve the failed invocation and candidate pin, keep the candidate read-only, and record the actual Codex transcript header. A successful alternate alias can explain routing behavior but does not satisfy a required exact provider route unless the owner explicitly authorizes that substitution and the acceptance procedure records it.

## Controlled A/B sequence

1. Revalidate the candidate pin and confirm no writer or duplicate verifier is active.
2. Preserve the failed command, provider selector, prompt, output path, schema path, CWD, environment source, and transcript.
3. Run a tiny no-tool sentinel through the exact failing client/model/provider first. This proves only transport and usable inference.
4. Run the owner-requested direct Codex control with the same model and read-only boundary, omitting only nonessential wrapper flags. A useful minimal diagnostic shape is:

```text
codex exec -m <exact-model> -s read-only -C <candidate-or-temp-cwd> -o <output> -
```

The prompt is supplied through stdin. Keep `--skip-git-repo-check`, `--ephemeral`, an explicit `model_provider`, and `--output-schema` out of the first control unless one is required by the candidate or safety contract. Add them back one at a time in later A/B runs; never change several variables and blame a single flag.

5. Compare the transcript header and durable output for both runs. Record model, provider alias, endpoint/API mode, sandbox, approval, reasoning setting, CWD, persistence, schema enforcement, retry settings, exit code, output bytes, and concrete error class.
6. If the control completes, independently revalidate the candidate identity after the run. A structured `ACCEPT`/`REJECT`/`BLOCKED` from a different provider alias remains alternate-route evidence; do not relabel it as the required exact-route verdict.

## Secret-safe curl representation

When the owner asks for a curl equivalent **to show or send to support**, show the command and do not execute it unless the owner separately asks for execution. Use only an environment-variable reference; never paste, print, hash, or persist the credential value.

```bash
curl --silent --show-error --max-time 60 \
  --request POST 'https://api.routera.one/v1/responses' \
  --header 'Authorization: Bearer '"${ROUTERA_CODEX_KEY}" \
  --header 'Content-Type: application/json' \
  --data-raw '{
    "model": "<exact-model>",
    "input": "Return exactly ROUTE_PROBE_OK and nothing else.",
    "max_output_tokens": 64
  }'
```

This represents the HTTP route only. Codex CLI flags such as `--output-schema`, `--ephemeral`, CWD selection, and output-last-message handling are client-local behavior and are not proof of a provider fallback. Treat HTTP 200 plus complete output as usable inference evidence, not candidate acceptance.

## Reporting rule

Use separate labels:

- `EXACT_ROUTE_VERDICT` — exact client/provider/model/API mode, identity-matched durable result, fresh gates.
- `ALTERNATE_ROUTE_DIAGNOSTIC` — a different provider alias or client used to isolate routing behavior.
- `TRANSPORT_ONLY` — sentinel or curl success without candidate review.
- `NO_VERDICT` — timeout, reconnect, HTTP error, missing/partial output, malformed result, or candidate mismatch.

A direct/default provider succeeding while an explicit alias fails proves a route/configuration difference, not by itself that a schema flag, fallback, balance condition, or candidate defect caused the failure. Isolate one variable per successor attempt.
