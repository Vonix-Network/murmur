# Exact Sol substantive availability and gate cwd

Use this reference for a locked candidate review when a route probe and a substantive verifier may have different outcomes. It is evidence procedure only; it never grants acceptance or production authority.

## Preflight

1. Freeze the candidate, manifest, parent-gate outputs, and pin. Recompute the pin digest and every scoped file hash before dispatch.
2. Verify each parent-gate command's working directory contains the expected package/config/manifest. Record `cwd`, command, exit code, and output path. A gate launched from the workflow parent instead of the candidate root can report `ENOENT` or missing-module errors that are harness failures, not candidate defects.
3. Run a tiny non-sensitive fixed-marker probe with the exact model and configured provider selector. In the currently verified Routera/Codex setup:

```bash
codex exec \
  -m openai/gpt-5.6-sol \
  -c model_provider=routera \
  -s read-only \
  --skip-git-repo-check --ephemeral \
  -C /tmp/sol-route-proof \
  -o /path/to/route-proof.txt \
  'Return exactly SOL_ROUTE_PROOF_OK and nothing else.'
```

A fixed-marker response proves only launcher reachability, exact identity, and a minimal response. It does **not** prove substantive review entitlement, balance, context capacity, or durable-output success.

## Substantive review

Launch a fresh exact candidate-pinned review with `openai/gpt-5.6-sol`, the configured provider selector, read-only sandbox, a pre-created output directory, a prompt-embedded JSON contract, and parent-owned output-last-message capture. Do **not** add `--output-schema` by default: the live Routera Responses route has returned provider `502` for schema-enforced requests while normal requests succeed. Only use schema enforcement after a fresh route-specific probe proves it works. Read back the transcript header and durable output from that invocation. Require exact candidate pin/manifest identity and a complete structured `ACCEPT`, `REJECT`, or `BLOCKED` result.

### Default-route recovery after provider transport failure

If the provider-specific attempt returns repeated reconnects/502s, times out, or produces no durable result, inspect its log/output and preserve the frozen candidate. Then run a fresh default-route attempt with exact model `openai/gpt-5.6-sol`, no `model_provider` override, `-s read-only`, `--skip-git-repo-check`, a disposable `-C`, one parent-owned `-o` file, and a compact pinned packet on stdin. For this recovery, omit `--output-schema`, require the JSON contract in the prompt, and validate it parent-side. The Codex transcript header's actual `model:` and `provider:` establish route identity; a broader provider label inside the JSON must be reported as a label discrepancy, not silently normalized. A complete default-route advisory is usable evidence for the same review role when the exact model, candidate pin, read-only boundary, and no-mutation status all match; it remains advisory and does not replace owner acceptance or effect authority.

If the initial invocation used `--ephemeral`, do not try to resume it: no rollout is available. Use a fresh candidate-pinned invocation; omit `--ephemeral` initially when a resumable continuation is genuinely required.

Classify these as `verification_blocked` / **no verdict**, even if the marker probe passed:

- `403 INSUFFICIENT_BALANCE` or other authorization/entitlement error;
- reconnect exhaustion, timeout, missing output, partial output, or prose-only completion;
- model/provider identity mismatch;
- candidate pin or manifest mismatch.

Preserve the frozen candidate and do not substitute parent-owned gates, worker prose, a same-lineage review, or a different model/provider that does not preserve the required independent-verifier contract. Retry after an entitlement fix only when the candidate remains unchanged; otherwise issue a successor pin and rerun parent gates.

A complete exact-Sol verdict is still candidate evidence only. Deployment, publication, service restart, messaging, credentials, database writes, DNS, and other effects remain separate owner-authorized steps.
