# Exact Routera/Codex CLI preflight

Use this reference when a named Codex CLI verifier (normally Terra for this owner) must use the Hermes-configured Routera route.

## Route separation

Hermes provider names and Codex provider names are separate namespaces. A Hermes route named `routera_codex` does not automatically create a Codex CLI provider named `routera` (or vice versa). Codex reads its own configuration under the process-selected Codex home.

Bind the Codex-side provider to the approved Routera endpoint using a protected environment-key reference, not an inline credential. The expected shape is:

```toml
[model_providers.routera]
base_url = "https://api.routera.one/v1"
env_key = "ROUTERA_CODEX_KEY"
wire_api = "responses"
```

The Hermes-side route should independently identify the same endpoint and `codex_responses` API mode. Do not infer route equivalence from matching names or from a model string in a prompt.

## Launcher preflight

1. Inspect only the exact launcher/config metadata needed, with credential values redacted. Never recursively search `/root`, `~/.codex`, `~/.hermes`, shell snapshots, transcripts, auth stores, caches, or environment dumps.
2. Bind the verifier contract before launching: when the packet names Codex CLI/Terra, do not use `delegate_task`, a native fan-out child, or a different Hermes model. The actual Codex launcher banner is the route evidence.
3. Verify `codex --version` and `codex exec --help`, then run the default-provider `codex exec` route without a provider override first. Use the exact named model, `--sandbox read-only`, `--ephemeral`, a pinned `-C` root, stdin prompt, and `-o` output path. Only add an explicit provider override when the contract requires it or the default route has been separately tested and documented.
4. Supply the provider key only through the approved protected secret-injection path. Never paste, print, echo, persist, interpolate into arguments, place in a prompt, or recover it by scraping a credential-bearing file or snapshot. If the protected binding is absent, stop with a route/setup blocker; do not improvise extraction.
5. Read back the transcript banner and durable probe output. Require the exact client, model, provider, sandbox, reasoning effort, fixed marker, and successful exit status. A route config, model string, child-process label, or clean transport exit alone is not route proof.

## Verifier invocation

After the bounded route probe passes, use a fresh exact model invocation against a frozen candidate packet. Keep the candidate source read-only by instruction and put all writable Gradle/cache/output state under a disposable verifier root. Use `-o` for the structured final verdict and read that file back after process completion. A complete JSON verdict must include the exact pin, artifact identity, check plan, fresh commands/results, findings, limitations, `mutations_made: false`, and withheld effect authority.

A route probe is only transport evidence. It does not prove candidate correctness, source identity, build reproducibility, artifact integrity, runtime activation, or acceptance.

## Credential incident boundary

If a raw credential-bearing value is read into tool/session state, stop candidate construction, verification, deployment, publication, and route retry. Treat verifier workspaces, prompts, logs, and reports created afterward as contaminated. Require owner-led revocation/rotation and secure cleanup, then start a fresh verifier packet/run. The claim that the provider does not log the value does not clear this boundary: the protected value was still exposed to an unapproved inspection channel.

## Failure classification

- `Model provider ... not found`: Codex configuration/home-selection problem; inspect only redacted metadata.
- `Missing environment variable: ROUTERA_CODEX_KEY`: protected secret binding is unavailable; do not extract a key from config or snapshots.
- Model-not-found/404, authorization/plan failure, timeout, partial output, or missing durable verdict: no independent verdict.
- Gradle/cache `EROFS` or `EPERM` inside the disposable verifier: verification-environment blocker, not candidate success or candidate defect. Repair only the disposable workspace and rerun the exact independent verifier.
