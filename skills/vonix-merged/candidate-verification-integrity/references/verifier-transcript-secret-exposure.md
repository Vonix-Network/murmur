# Verifier transcript secret-exposure gate

Use this reference whenever a model-driven reviewer/verifier runs under a shell, Codex, Claude, or another CLI wrapper.

## Preflight

1. Treat the complete execution log as credential-bearing by default.
2. Explicitly forbid `env`, `printenv`, shell snapshots, credential-store reads, recursive searches of home/config/cache/session trees, and commands that can emit inherited environment values.
3. Provide only sanitized route metadata in the review packet: model ID, provider alias, API mode, sandbox, and fixed-marker result. Never pass raw environment values to the reviewer.
4. Keep the candidate workspace read-only and keep reviewer output in a separate restricted evidence directory.

## Post-run gate

1. Inspect the final message and the full execution log before using any verdict.
2. Search only for credential classes/patterns in a way that does not print matched lines or values; metadata-only scanning is required.
3. If an API key, bearer token, private key, signed URL, credential-bearing connection string, or equivalent protected value appears, classify the review as contaminated and as having **no usable verdict**, even if the process exited 0, used a read-only sandbox, or returned `APPROVE`/`REVISE`.
4. Stop implementation, acceptance, deployment, publication, and further review. Report only the affected credential class and route; never repeat the value.
5. Require owner-led revocation/rotation. Preserve the contaminated log only where incident procedure permits and do not copy it into prompts, reports, tickets, or chat.
6. After the credential boundary is closed, issue a successor candidate/evidence pin, regenerate the review packet, and rerun the complete independent review. Do not reuse the contaminated verdict or promote parent-owned evidence.

## Scope boundary

A clean route probe proves transport only. It does not prove that a substantive review was secret-safe. A read-only sandbox constrains writes, not model commands that read inherited environment state. Acceptance and all owner effects remain separate from the replacement review.

## Credential-identity reconciliation for Venary/Pterodactyl

Do not infer that an exposed environment-variable name identifies the same credential as a newer encrypted application setting.

- In the current Venary RAM Protection design, `PTERODACTYL_SETTINGS_KEK` is the only environment secret used to open stored panel credentials. The panel API keys are stored encrypted in `pterodactyl_settings` under the default `api_key` entry and panel-scoped entries such as `kinetic.api_key`; never read or print their values.
- `PTERODACTYL_CLIENT_API_KEY` may belong to a legacy MCP/profile environment route and, by itself, does not prove that the encrypted Venary value was exposed or that both names held the same physical token.
- Reconcile source references, process/config lineage, panel lane, and protected non-secret token metadata or connection-test readback before telling the owner which credential to rotate. A variable name alone is insufficient identity evidence.
- If identity remains uncertain, revoke the credential proven exposed, verify the encrypted application setting through metadata-only/protected connection checks, and update the stored setting only when it is confirmed to be the same credential or is independently invalid. Treat separately inherited credentials as exposed only when the contaminated transcript proves they were present.
- A revoked environment credential still leaves the verifier verdict unusable. Credential rotation closes the boundary; it does not repair contaminated evidence. Issue a successor pin and rerun the independent review with environment-value output prohibited.
