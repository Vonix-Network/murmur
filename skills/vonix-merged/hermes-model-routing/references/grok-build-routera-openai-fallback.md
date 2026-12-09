# Grok fallback routing sequence — owner-authorized conditional route

The default route remains the authenticated Grok Build CLI with exact model `grok-4.6`. Direct Routera OpenAI is **not** a silent default replacement. It is a same-contract fallback only when the owner explicitly authorizes it and a fresh live probe proves the exact model/API pair.

## Verified conditional fallback

1. Attempt the authenticated Grok Build CLI with exact model `grok-4.6`.
2. If that route is unavailable or blocked, confirm the owner-authorized fallback contract: Luna may implement a bounded non-sensitive candidate, while direct Routera `routera_openai` performs a read-only advisory review.
3. Inspect the live `routera_openai` configuration without printing credentials. A stale Hermes model registry can advertise only `xai/grok-4.5` even when the provider API accepts `xai/grok-4.6`; do not mutate Hermes configuration as part of a fallback probe unless separately authorized.
4. Probe the exact OpenAI-compatible route at `/v1/chat/completions` with model `xai/grok-4.6` and a tiny non-sensitive fixed-response request. Require HTTP 200, returned model `grok-4.6`, and complete visible text. Catalog visibility or a successful Hermes CLI invocation with a different model is not proof.
5. For a repository review, send a bounded sanitized packet containing the exact candidate snippets/hashes and acceptance questions. Direct Routera has no local filesystem authority, so do not ask it to inspect the repository or apply edits.
6. Require a visible complete final report with explicit headings. A 200 response containing only a plan/preamble, hidden reasoning, partial output, timeout, or missing content is **no verdict**; retry once with a compact prompt that requires the final report in the same turn, then stop if incomplete.
7. Record the direct route, exact model, HTTP result, returned model, packet digest, and durable review path. Call the result “direct Routera Grok review,” not “Grok Build” or Hermes CLI review.
8. Luna independently reruns local gates and owns candidate acceptance. The direct Routera review is advisory and never authorizes deployment, migration, publication, Discord edits, or other effects.

## Operational proof requirements

- Verify route identity from returned model/usable text, not exit code alone.
- Keep packets non-sensitive and omit credentials, raw production ticket contents, and unrelated dirty-tree data.
- Preserve the original issue scope; do not widen implementation merely because the fallback has more context.
- Use actual Sol through Routera for independent read-only verification when risk triggers it; same-family direct Grok review is not independent Sol verification.
- If direct Routera cannot produce a complete review, use the same-contract Luna/native fallback or stop; do not claim a review from transport success alone.

A direct route probe has this shape (source the key from active config without printing it):

```python
POST https://api.routera.one/v1/chat/completions
Authorization: Bearer <redacted>
{"model":"xai/grok-4.6","messages":[{"role":"user","content":"Reply with exactly: ROUTERA_GROK46_OK"}],"temperature":0,"max_tokens":32}
```

The Hermes CLI shape remains useful only for models actually registered in the active Hermes provider mapping:

```text
hermes chat --provider routera_openai --model xai/grok-4.5 --query "<bounded non-sensitive brief>" --max-turns 1 --quiet
```

Treat an empty result, provider failure, model mismatch, incomplete visible response, or CLI/API disagreement as route evidence to investigate—not as proof that the provider itself is unavailable.
