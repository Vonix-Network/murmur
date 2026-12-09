# Terra Codex verifier retry

Use this reference for an owner-directed exact-candidate Terra review through the Codex CLI. It is advisory verification only; it never authorizes acceptance or effects.

## Preflight the installed CLI

Run `codex exec --help` and confirm the installed client exposes:

- `--model <MODEL>`;
- `--sandbox read-only`;
- `--config key=value`;
- `-C/--cd`;
- `-o/--output-last-message`;
- stdin prompt mode via a positional `-`;
- optionally `--output-schema`.

Do not infer syntax from an older wrapper or from a model/provider string in a prompt. In the current Codex CLI, `-` means “read the review brief from stdin,” and `-o` is the short form of `--output-last-message`.

## Route order and exact command

For Terra, use exact model `openai/gpt-5.6-terra` and `xhigh` reasoning. Start with no provider override so the transcript records the configured default provider:

```bash
codex exec --ephemeral --skip-git-repo-check --color never \
  --sandbox read-only \
  --model openai/gpt-5.6-terra \
  --config model_reasoning_effort=xhigh \
  -C /absolute/verifier-workdir \
  --output-last-message /absolute/verdict.json \
  - < /absolute/terra-review-brief.md
```

Before the substantive run, use a bounded fixed-marker probe with the same model, sandbox, CWD class, and reasoning setting. Read back the transcript header and marker output. The header must show the exact model, actual provider, read-only sandbox, and `reasoning effort: xhigh`.

If the default route fails, reconnects, returns a provider/API error, or produces no complete durable result, inspect the output file, process state, and log before retrying. A same-contract fallback may add the explicitly configured **Codex-side** provider override:

```bash
--config model_provider=routera
```

`routera_codex` is a Hermes-side route name, not the Codex provider name used by the installed CLI. Confirm the selected provider in the transcript header; never infer it from the override string alone. Preserve every other route, model, risk, scope, and read-only setting. Record the fallback as a route change, not as proof that the default route was healthy.

## Durable-result gate

Truncate/remove the intended output file before each fresh invocation and use a unique output/log pair for each attempt. Bound the process externally. After completion, require all of:

1. the transcript header identifies `openai/gpt-5.6-terra`, the actual provider, `read-only`, and `xhigh`;
2. the process has exited and no duplicate verifier remains;
3. the output-last-message file exists, is non-empty, parses as JSON, and names the exact candidate pin/digest;
4. the verdict is one of `ACCEPT`, `REJECT`, or `BLOCKED` with every required check, findings, unavailable evidence, mutations, and effects fields;
5. the candidate pin and live artifact hashes still match after review.

A fixed-marker probe proves transport only. A clean exit, a large transcript, a timeout, a reconnect loop, a 502/5xx response, or an absent/partial output file is **no verdict**. Preserve the failed attempt and do not report it as a candidate finding.

`--output-schema` is a valid current CLI option and may be used for strict JSON enforcement, but the review brief must still require the full candidate-pinned contract. If the provider fails before inference, schema presence is not evidence about the candidate; inspect the transport error and retry only under the route order above.

Acceptance remains separate from the Terra recommendation and from deployment, publication, restart, messaging, credentials, and every other owner-authorized effect.
